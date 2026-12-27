//! WebTransport for browsers: QUIC over UDP, a small HTTP/3 greeting, then datagrams and one stream for messages.
//! Only what a session needs: the settings, the answer 200 to the one CONNECT request, and the two prefixes of WebTransport. Headers of the request are not read; who the player is comes in the first message.
use bytes::{Bytes, BytesMut};
use quinn::{Connection, RecvStream, SendStream};
use std::time::Duration;

const WT_STREAM: u64 = 0x41;

pub fn put(b: &mut Vec<u8>, v: u64) {
    match v {
        0..=63 => b.push(v as u8),
        64..=16383 => b.extend_from_slice(&((v as u16) | 0x4000).to_be_bytes()),
        16384..=1073741823 => b.extend_from_slice(&((v as u32) | 0x8000_0000).to_be_bytes()),
        _ => b.extend_from_slice(&(v | 0xc000_0000_0000_0000).to_be_bytes()),
    }
}
async fn varint(r: &mut RecvStream) -> Option<u64> {
    let mut b = [0u8; 8];
    r.read_exact(&mut b[..1]).await.ok()?;
    let n = 1usize << (b[0] >> 6);
    if n > 1 {
        r.read_exact(&mut b[1..n]).await.ok()?;
    }
    let mut v = (b[0] & 63) as u64;
    for x in &b[1..n] {
        v = v << 8 | *x as u64;
    }
    Some(v)
}

/// A session: datagrams go through `conn`, messages through the stream that the browser opened.
pub struct Session {
    pub conn: Connection,
    pub id: Vec<u8>, // prefix of every datagram: which session it belongs to
    pub tx: SendStream,
    pub rx: RecvStream,
    _keep: (SendStream, SendStream, RecvStream), // our control stream and the request stay open as long as the session
}
impl Session {
    pub fn send(&self, body: &[u8]) {
        let mut b = BytesMut::with_capacity(self.id.len() + body.len());
        b.extend_from_slice(&self.id);
        b.extend_from_slice(body);
        let _ = self.conn.send_datagram(b.freeze());
    }
    /// What a datagram carries, without its prefix.
    pub fn body(&self, b: Bytes) -> Option<Bytes> {
        b.starts_with(&self.id).then(|| b.slice(self.id.len()..))
    }
}

pub async fn accept(conn: Connection) -> Option<Session> {
    tokio::time::timeout(Duration::from_secs(8), greet(conn)).await.ok()?
}
async fn greet(conn: Connection) -> Option<Session> {
    // our settings: extended CONNECT, datagrams, WebTransport (under the names of the drafts that browsers speak)
    let mut s = vec![];
    for (k, v) in [(0x01u64, 0u64), (0x07, 0), (0x08, 1), (0x33, 1), (0xffd277, 1), (0x2b603742, 1), (0xc671706a, 1)] {
        put(&mut s, k);
        put(&mut s, v);
    }
    let mut hello = vec![0x00]; // a control stream
    put(&mut hello, 0x04);
    put(&mut hello, s.len() as u64);
    hello.extend(s);
    let mut control = conn.open_uni().await.ok()?;
    control.write_all(&hello).await.ok()?;
    // the browser's own one-way streams: settings and header tables. We use no table, so they are read and forgotten
    let c = conn.clone();
    tokio::spawn(async move {
        while let Ok(mut r) = c.accept_uni().await {
            tokio::spawn(async move {
                let mut b = [0u8; 512];
                while let Ok(Some(_)) = r.read(&mut b).await {}
            });
        }
    });
    let mut request: Option<(SendStream, RecvStream, u64)> = None;
    loop {
        let (mut tx, mut rx) = conn.accept_bi().await.ok()?;
        let mut kind = varint(&mut rx).await?;
        if kind == WT_STREAM {
            let id = varint(&mut rx).await?;
            let (a, b, session) = request?;
            if id != session {
                return None;
            }
            let mut p = vec![];
            put(&mut p, session / 4);
            return Some(Session { conn, id: p, tx, rx, _keep: (control, a, b) });
        }
        while kind != 0x01 {
            // a frame that only tests whether servers skip what they do not know
            let n = varint(&mut rx).await?;
            skip(&mut rx, n).await?;
            kind = varint(&mut rx).await?;
        }
        let n = varint(&mut rx).await?;
        skip(&mut rx, n).await?;
        if request.is_some() {
            return None;
        }
        let id = rx.id().index() * 4;
        let mut h = vec![0x00, 0x00, 0xd9]; // :status 200
        let (name, value) = (b"sec-webtransport-http3-draft", b"draft02");
        h.extend_from_slice(&[0x27, (name.len() - 7) as u8]);
        h.extend_from_slice(name);
        h.push(value.len() as u8);
        h.extend_from_slice(value);
        let mut f = vec![0x01];
        put(&mut f, h.len() as u64);
        f.extend(h);
        tx.write_all(&f).await.ok()?;
        request = Some((tx, rx, id));
    }
}
async fn skip(r: &mut RecvStream, mut n: u64) -> Option<()> {
    if n > 65536 {
        return None;
    }
    let mut b = [0u8; 1024];
    while n > 0 {
        let k = b.len().min(n as usize);
        r.read_exact(&mut b[..k]).await.ok()?;
        n -= k as u64;
    }
    Some(())
}

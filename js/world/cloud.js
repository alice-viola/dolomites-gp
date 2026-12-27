// The packed maps on Cloudflare. The name holds the version, so a file there never changes and an old page still finds the old one. Empty: everything comes from the game's own server.
export const FAR = 'https://maps.dolomitesgp.com/';
/** Name of a packed file there: assets/garda/terrain.bin.gz -> garda/terrain.bin.<version>.gz. The small files stay on the own server. */
export const far = (path, version) => version && path.endsWith('.gz') ? path.replace(/^assets\//, '').replace(/gz$/, version + '.gz') : '';

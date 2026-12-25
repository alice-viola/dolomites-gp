// Full-screen passes
import * as THREE from 'three';
const scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
const mesh = new THREE.Mesh(geo); mesh.frustumCulled = false; scene.add(mesh); scene.matrixAutoUpdate = false;
export class Pass {
  constructor(fragment, uniforms = {}, defines = {}) { this.u = uniforms; this.m = new THREE.ShaderMaterial({ uniforms, defines, depthTest: false, depthWrite: false, toneMapped: false, blending: THREE.NoBlending, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: `precision highp float; precision highp int; precision highp sampler2DArray; precision highp sampler2DShadow; varying vec2 vUv;\n${fragment}` }); }
  render(r, target, layer = 0, viewport = null) { mesh.material = this.m; r.setRenderTarget(target, layer); if (viewport) target.viewport.set(...viewport); r.render(scene, cam); }
}
export const rt = (w, h, o = {}) => { const t = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false, ...o }); return t; };

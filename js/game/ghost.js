// See-through ghost car: glowing outline, no shadow
import * as THREE from 'three';
export const ghostMaterial = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, uniforms: { uK: { value: 1 } }, vertexShader: `#include <common>
#include <skinning_pars_vertex>
varying vec3 vN,vV; void main(){
#include <beginnormal_vertex>
#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <begin_vertex>
#include <skinning_vertex>
vec4 w=modelMatrix*vec4(transformed,1.); vN=mat3(modelMatrix)*objectNormal; vV=cameraPosition-w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`, fragmentShader: 'varying vec3 vN,vV; uniform float uK; void main(){ float f=pow(1.-abs(dot(normalize(vN),normalize(vV))),2.2); gl_FragColor=vec4(vec3(.25,1.5,2.6)*(.10+f*1.5)*uK,0.); }' });

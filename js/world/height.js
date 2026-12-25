// Materials used for depth-only and top-down height rendering
import * as THREE from 'three';
export const heightMat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying float vY; void main(){ vec4 p=vec4(position,1.);\n#ifdef USE_INSTANCING\np=instanceMatrix*p;\n#endif\np=modelMatrix*p; vY=p.y; gl_Position=projectionMatrix*viewMatrix*p; }', fragmentShader: 'varying float vY; void main(){ gl_FragColor=vec4(vY,0.,0.,1.); }' });
export const depthMat = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide });

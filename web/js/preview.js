import * as T from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {Track,elevation} from './track.js';
import {buildSierra} from './sierra.js';

async function preview(){
const track=new Track(),scene=new T.Scene(),group=new T.Group();
scene.add(group);const {stands}=await buildSierra(group,track);
const renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFShadowMap;
document.body.append(renderer.domElement);
const camera=new T.PerspectiveCamera(65,1,.15,2600);
const sky=new T.Mesh(new T.SphereGeometry(1820,48,32),new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,
  vertexShader:'varying vec3 dir; void main(){ dir=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 dir;
    void main(){
      vec3 n=normalize(dir);
      vec3 blue=mix(vec3(.69,.79,.86),vec3(.085,.28,.54),smoothstep(.0,.74,n.y));
      gl_FragColor=vec4(blue+vec3(.88,.72,.49)*pow(max(0.,dot(n,normalize(vec3(-125.,125.,78.)))),16.),1.);
      #include <colorspace_fragment>
    }`
}));
scene.add(sky);
scene.fog=new T.FogExp2(0xbacdd8,.0016);
scene.add(new T.HemisphereLight(0xd4e6ff,0xe5d3b9,1.28));
const sun=new T.DirectionalLight(0xffedd3,3.1);
sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);
Object.assign(sun.shadow.camera,{left:-75,right:75,bottom:-75,top:75,far:400});
sun.shadow.normalBias=.035;scene.add(sun,sun.target);
const $=id=>document.getElementById(id);
let aerial=false,site=null,nextSite=0,angle=0;
function draw(){
  const s=track.startS+track.length*Number($('station').value)/1000;
  const p=track.at(s),q=track.at(s+12),h=elevation(p.x,p.y);
  $('info').textContent='Cota +'+Math.round(h)+' m';
  scene.fog.density=aerial?.00032:.00135;
  if(aerial){
    camera.position.set(35,574,124);camera.lookAt(0,0,-200);
  }else if(site){
    const [x,y]=track.point(site.s+(site.s===221?Math.min(angle,1):angle),site.side*5.1);
    camera.position.set(x,elevation(x,y)+1.59,-y);
    camera.lookAt(site.x,elevation(site.x,site.y)+.97,-site.y);
  }else{
    camera.position.set(p.x+2*p.ty,h+1.62,-p.y+2*p.tx);
    camera.lookAt(q.x+2*q.ty,elevation(q.x,q.y)+1.35,-q.y+2*q.tx);
  }
  sun.target.position.set(p.x,h,-p.y);sun.position.copy(sun.target.position).add(new T.Vector3(-125,125,78));
  sky.position.copy(camera.position);renderer.render(scene,camera);
}
$('station').oninput=()=>{site=null;draw()};
$('people').onclick=()=>{
  angle=-2;site=stands[(5+nextSite++)%stands.length];
  aerial=false;$('view').textContent='Vista aérea';
  $('station').value=Math.round(((site.s-track.startS+track.length)%track.length)*1000/track.length);
  draw();
};
$('angle').onclick=()=>{
  if(!site)$('people').click();
  angle=angle===-2?4:angle===4?-6:-2;
  draw();
};
$('finish').onclick=()=>{
  site=null;aerial=false;$('station').value=15;$('view').textContent='Vista aérea';draw();
};
$('view').onclick=()=>{site=null;aerial=!aerial;$('view').textContent=aerial?'Carretera':'Vista aérea';draw()};
$('save').onclick=async()=>{
  const data=await new GLTFExporter().parseAsync(group,{binary:true});
  draw();
  const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([data]));
  link.download='Sierra-Alta.glb';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
};
window.onresize=()=>{
  renderer.setSize(innerWidth,innerHeight);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();draw();
};
window.onresize();
}
preview();

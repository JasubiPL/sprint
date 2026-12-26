// Cuenta de Sprint: usuario y contraseña, sin correo. Supabase exige un correo; se usa uno interno que nadie recibe.
// La dirección y la llave son públicas: lo que protege los datos son los permisos de la base.
const LOCAL=self.__sprint?.supabase,URL_=LOCAL??'https://tpavkwmccvppaatenzvk.supabase.co',KEY='sb_publishable_Ejbk2PqVorGVpYGHpDLCEw_TSrbiVQK';
export const NAME=/^[A-Za-z0-9_]{3,14}$/,MIN=8;
const OFF='No hay conexión con el servidor. Revisa tu internet.';
let ready;
// supabase.js solo se descarga cuando alguien toca Con amigos.
const client=()=>ready??=import('./supabase.js').then(({createClient})=>createClient(URL_,KEY,{auth:{storageKey:'sprint.auth',detectSessionInUrl:false}})).catch(e=>{ready=null;throw e});
export class Account{
  me=null;sb=null;
  async load(){
    try{this.sb=await client()}catch{throw Error(OFF)}
    const {data}=await this.sb.auth.getSession(),u=data.session?.user;this.me=u?.app_metadata?.sprint_name?{name:u.app_metadata.sprint_name}:null;return this.me;
  }
  // kind: crear o entrar
  async open(kind,name,password){
    name=name.trim();
    if(!NAME.test(name))throw Error('El usuario lleva de 3 a 14 letras sin acento, números o guion bajo.');
    if(password.length<MIN)throw Error(`La contraseña lleva al menos ${MIN} caracteres.`);
    if(!this.sb)await this.load();
    if(kind==='crear'){
      let r,j;try{r=await fetch(URL_+'/functions/v1/cuenta',{method:'POST',headers:{'content-type':'application/json',apikey:KEY},body:JSON.stringify({name,password})});j=await r.json()}catch{throw Error(OFF)}
      if(!r.ok)throw Error(j.error||'No se pudo crear la cuenta. Intenta otra vez.');
    }
    const {error}=await this.sb.auth.signInWithPassword({email:name.toLowerCase()+'@usuarios.sprint.jasubip.com',password});
    if(error)throw Error(error.code==='invalid_credentials'?'Usuario o contraseña incorrectos.':error.status===429?'Demasiados intentos. Espera unos minutos.':error.status?'No se pudo entrar. Intenta otra vez.':OFF);
    await this.load();
  }
  async close(){this.me=null;await this.sb?.auth.signOut({scope:'local'}).catch(()=>{})}
}

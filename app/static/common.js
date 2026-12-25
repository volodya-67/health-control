// Общие функции всех страниц: запросы к API, вход, тема, уведомления.
const $ = id => document.getElementById(id);
const TOKEN="vitalis-token";
let currentUser=null;

function today(){
  const d=new Date();
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`;
}

function esc(value){
  return String(value ?? "").replace(/[&<>"']/g,c=>({
    "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
  }[c]));
}

const money=value=>Number(value).toLocaleString("ru-RU")+" ₸";

function toast(message){
  document.querySelector(".toast")?.remove();
  const el=document.createElement("div");
  el.className="toast";
  el.textContent=message;
  document.body.appendChild(el);
  setTimeout(()=>el.remove(),3000);
}

const isLoggedIn=()=>Boolean(localStorage.getItem(TOKEN));

function requireLogin(){
  if(isLoggedIn())return true;
  location.href="/login?next="+encodeURIComponent(location.pathname+location.hash);
  return false;
}

function logout(){
  localStorage.removeItem(TOKEN);
  location.href="/login";
}

function errorText(data){
  if(Array.isArray(data?.detail))
    return data.detail.map(e=>{
      const field=e.loc.at(-1);
      return e.loc.length>1?`${FIELDS[field]||field}: ${e.msg}`:e.msg;
    }).join("\n");
  return data?.detail || "Ошибка сервера";
}

const FIELDS={name:"Имя или название",email:"Адрес",password:"Пароль",phone:"Телефон",address:"Адрес доставки",
  price:"Цена",stock:"Остаток",weight:"Вес",height:"Рост",pulse:"Пульс",sleep:"Сон",sys:"Верхнее давление",
  dia:"Нижнее давление",steps:"Шаги",day:"Дата",quantity:"Количество"};

async function api(path,method="GET",body){
  const headers={};
  if(isLoggedIn()) headers.Authorization="Bearer "+localStorage.getItem(TOKEN);
  if(body && !(body instanceof URLSearchParams)){
    headers["Content-Type"]="application/json";
    body=JSON.stringify(body);
  }
  const response=await fetch(path,{method,headers,body});
  if(response.status===401 && path!=="/api/auth/token"){
    localStorage.removeItem(TOKEN);
    requireLogin();
  }
  const data=response.status===204?null:await response.json().catch(()=>null);
  if(!response.ok) throw new Error(errorText(data));
  return data;
}

// Обёртка обработчиков: ошибка запроса показывается пользователю.
const guard=fn=>async(...args)=>{
  try{ return await fn(...args); }
  catch(error){ toast(error.message); }
};

function setTheme(theme){
  document.body.classList.toggle("dark",theme==="dark");
  localStorage.setItem("vitalis-theme",theme);
}

const toggleTheme=guard(async()=>{
  const theme=document.body.classList.contains("dark")?"light":"dark";
  setTheme(theme);
  if(typeof state!=="undefined") state.theme=theme;
  if(isLoggedIn()) await api("/api/profile","PATCH",{theme});
});

function showUser(name){
  $("greeting").textContent=name?`Привет, ${name}!`:"Добро пожаловать!";
  $("avatar").textContent=(name||"V").charAt(0).toUpperCase();
}

const addToCart=guard(async(id,quantity=1)=>{
  if(!requireLogin())return;
  await api("/api/cart/items","POST",{product_id:id,quantity:Number(quantity)});
  toast("Товар добавлен в корзину");
});

setTheme(localStorage.getItem("vitalis-theme")||"light");
$("todayLabel").textContent=new Date().toLocaleDateString("ru-RU",{
  weekday:"long",day:"numeric",month:"long",year:"numeric"
});
$("loginLink").hidden=isLoggedIn();
$("logoutLink").hidden=!isLoggedIn();
const userReady=isLoggedIn()
  ? api("/api/profile").then(p=>{
      currentUser=p;showUser(p.name);setTheme(p.theme);
      $("adminLink").hidden=p.role!=="admin";
      return p;
    }).catch(()=>null)
  : Promise.resolve(null);

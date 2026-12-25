// Состояние страницы. Данные загружаются с сервера и сохраняются через REST API.
const state={name:"",waterGoal:2000,stepGoal:8000,sleepGoal:8,calorieGoal:2200,
  theme:"light",health:[],food:[],water:{},habits:{}};

function applyProfile(p){
  Object.assign(state,{name:p.name,waterGoal:p.water_goal,stepGoal:p.step_goal,
    sleepGoal:p.sleep_goal,calorieGoal:p.calorie_goal,theme:p.theme});
}

const fromEntry=e=>({...e,date:e.day});

async function loadState(){
  const day=today();
  const [profile,health,food,water,habitList]=await Promise.all([
    api("/api/profile"),api("/api/health"),api(`/api/food?date=${day}`),
    api(`/api/water/${day}`),api(`/api/habits/${day}`)
  ]);
  applyProfile(profile);
  state.health=health.map(fromEntry);
  state.food=food.map(fromEntry);
  state.water={[day]:water.amount_ml};
  state.habits={[day]:habitList.completed};
}

function navigate(page){
  document.querySelectorAll(".page").forEach(el=>
    el.classList.toggle("active",el.id===page)
  );
  document.querySelectorAll(".nav-btn").forEach(el=>
    el.classList.toggle("active",el.dataset.page===page)
  );
  $("sidebar").classList.remove("open");
  history.replaceState(null,"","#"+page);
  renderAll();
  window.scrollTo({top:0,behavior:"smooth"});
}

document.querySelectorAll(".nav-btn[data-page]").forEach(btn=>
  btn.addEventListener("click",e=>{e.preventDefault();navigate(btn.dataset.page);})
);

function latest(){
  return [...state.health].sort((a,b)=>b.date.localeCompare(a.date))[0] || {};
}

function todayHealth(){
  return state.health.find(x=>x.date===today()) || {};
}

function display(v,suffix=""){
  return v===undefined || v===null || v===""
    ?"—":esc(v)+suffix;
}

function pct(value,goal){
  return Math.min(100,Math.max(0,value/goal*100 || 0));
}

function renderDashboard(){
  const last=latest();
  const day=todayHealth();
  const metrics=[
    ["⚖","Вес",last.weight,"кг"],
    ["♡","Пульс",last.pulse,"уд/мин"],
    ["↗","Давление",
      last.sys && last.dia?`${last.sys}/${last.dia}`:null,"мм рт. ст."],
    ["☾","Продолжительность сна",last.sleep,"ч"]
  ];

  $("metrics").innerHTML=metrics.map(m=>`
    <div class="card metric">
      <div class="metric-top">
        <div class="metric-icon">${m[0]}</div>
        <span class="tag">Дневник</span>
      </div>
      <div class="metric-label">${m[1]}</div>
      <div class="metric-value">
        ${display(m[2])} <small>${m[3]}</small>
      </div>
      <div class="muted">${last.date || "Нет измерений"}</div>
    </div>
  `).join("");

  const water=state.water[today()] || 0;
  $("waterRing").style.setProperty("--progress",pct(water,state.waterGoal)+"%");
  $("waterAmount").textContent=water;
  $("waterGoalLabel").textContent=`из ${state.waterGoal} мл`;

  const goals=[
    ["Шаги",day.steps || 0,state.stepGoal,"шагов"],
    ["Сон",day.sleep || 0,state.sleepGoal,"часов"],
    ["Вода",water,state.waterGoal,"мл"]
  ];

  $("dailyGoals").innerHTML=goals.map(g=>`
    <div class="card">
      <h3>${g[0]}</h3>
      <div class="metric-value">
        ${g[1]} <small>/ ${g[2]} ${g[3]}</small>
      </div>
      <div class="progress">
        <div style="width:${pct(g[1],g[2])}%"></div>
      </div>
      <p class="muted">${Math.round(pct(g[1],g[2]))}% от цели</p>
    </div>
  `).join("");

  renderChart();
}

function renderChart(){
  const records=state.health
    .filter(x=>Number.isFinite(x.weight) && x.weight>0)
    .sort((a,b)=>a.date.localeCompare(b.date))
    .slice(-14);

  if(!records.length){
    $("weightChart").innerHTML=`
      <div class="empty">
        <div style="font-size:35px;margin-bottom:12px">↗</div>
        Пока недостаточно данных.<br>
        Добавь вес в дневник здоровья.
      </div>`;
    return;
  }

  const weights=records.map(r=>r.weight);
  const min=Math.min(...weights)-1;
  const max=Math.max(...weights)+1;
  const W=640,H=235;

  const pts=records.map((r,i)=>[
    records.length===1?W/2:50+i*(W-85)/(records.length-1),
    18+(max-r.weight)/(max-min)*170
  ]);

  const line=pts.map((p,i)=>
    `${i===0?"M":"L"} ${p[0]} ${p[1]}`
  ).join(" ");

  let grid="";
  for(let i=0;i<5;i++){
    const y=18+i*42.5;
    const val=max-i*(max-min)/4;
    grid+=`<line x1="48" y1="${y}" x2="610" y2="${y}"
      stroke="var(--border)" stroke-dasharray="4 5"/>
      <text x="2" y="${y+4}" fill="var(--muted)"
      font-size="11">${val.toFixed(1)}</text>`;
  }

  const labels=pts.map((p,i)=>{
    if(i%Math.ceil(records.length/6)!==0 && i!==records.length-1)
      return "";
    return `<text x="${p[0]}" y="220" font-size="11"
      text-anchor="middle" fill="var(--muted)">
      ${esc(records[i].date.slice(5))}</text>`;
  }).join("");

  $("weightChart").innerHTML=`
    <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="График веса">
      <defs>
        <linearGradient id="chartGradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="var(--green)" stop-opacity=".25"/>
          <stop offset="100%" stop-color="var(--green)" stop-opacity="0"/>
        </linearGradient>
      </defs>
      ${grid}
      <path d="${line} L ${pts.at(-1)[0]} 188 L ${pts[0][0]} 188 Z"
        fill="url(#chartGradient)"/>
      <path d="${line}" fill="none" stroke="var(--green)"
        stroke-width="3" stroke-linejoin="round"/>
      ${pts.map((p,i)=>`<circle cx="${p[0]}" cy="${p[1]}"
        r="4.5" fill="var(--green)">
        <title>${esc(records[i].date)}: ${weights[i]} кг</title>
        </circle>`).join("")}
      ${labels}
    </svg>`;
}

const addWater=guard(async amount=>{
  const day=today();
  const total=Math.max(0,(state.water[day]||0)+amount);
  state.water[day]=(await api(`/api/water/${day}`,"PUT",{amount_ml:total})).amount_ml;
  renderDashboard();
});

$("healthDate").value=today();

$("healthForm").addEventListener("submit",guard(async e=>{
  e.preventDefault();
  const f=Object.fromEntries(new FormData(e.target));
  if(f.date>today()){
    toast("Дата измерения не может быть в будущем");
    return;
  }
  if(Boolean(f.sys)!==Boolean(f.dia)){
    toast("Укажи оба значения давления");
    return;
  }
  if(f.sys && Number(f.sys)<=Number(f.dia)){
    toast("Проверь значения давления");
    return;
  }

  const record={};
  for(const key of ["weight","height","pulse","sleep","sys","dia","steps"]){
    if(f[key]!=="") record[key]=Number(f[key]);
  }
  if(f.mood) record.mood=f.mood;
  if(!Object.keys(record).length){
    toast("Укажи хотя бы один показатель");
    return;
  }

  // Запись за дату одна: существующая дополняется, новая создаётся.
  const old=state.health.find(x=>x.date===f.date);
  const saved=old
    ? await api(`/api/health/${old.id}`,"PATCH",record)
    : await api("/api/health","POST",{day:f.date,...record});
  state.health=state.health.filter(x=>x.date!==f.date);
  state.health.push(fromEntry(saved));
  $("healthForm").reset();
  $("healthDate").value=today();
  renderAll();
  toast("Показатели сохранены");
}));

function renderHealth(){
  const r=latest();
  const bmi=r.weight && r.height
    ? (r.weight/Math.pow(r.height/100,2)).toFixed(1):"—";

  const rows=[
    ["Вес",display(r.weight," кг")],
    ["Рост",display(r.height," см")],
    ["ИМТ",bmi],
    ["Пульс",display(r.pulse," уд/мин")],
    ["Давление",r.sys&&r.dia?`${r.sys}/${r.dia}`:"—"],
    ["Сон",display(r.sleep," ч")],
    ["Шаги",display(r.steps)],
    ["Самочувствие",display(r.mood)]
  ];

  $("latestHealth").innerHTML=rows.map(row=>`
    <div style="display:flex;justify-content:space-between;
      padding:15px 0;border-bottom:1px solid var(--border)">
      <span class="muted">${row[0]}</span><strong>${row[1]}</strong>
    </div>
  `).join("");

  $("healthHistory").innerHTML=[...state.health]
    .sort((a,b)=>b.date.localeCompare(a.date)).map(x=>`
      <tr>
        <td>${esc(x.date)}</td>
        <td>${display(x.weight," кг")}</td>
        <td>${display(x.pulse)}</td>
        <td>${x.sys&&x.dia?`${x.sys}/${x.dia}`:"—"}</td>
        <td>${display(x.sleep," ч")}</td>
        <td>${display(x.steps)}</td>
        <td><button class="btn btn-danger"
          onclick="deleteHealth(${x.id})">Удалить</button></td>
      </tr>
    `).join("")||`<tr><td colspan="7" class="empty">Записей пока нет</td></tr>`;
}

const deleteHealth=guard(async id=>{
  if(!confirm("Удалить измерение?"))return;
  await api(`/api/health/${id}`,"DELETE");
  state.health=state.health.filter(x=>x.id!==id);
  renderAll();
});

$("foodForm").addEventListener("submit",guard(async e=>{
  e.preventDefault();
  const f=Object.fromEntries(new FormData(e.target));
  if(!f.name.trim())return;
  const saved=await api("/api/food","POST",{
    day:today(),name:f.name.trim(),meal:f.meal,
    calories:Number(f.calories),protein:Number(f.protein),
    fat:Number(f.fat),carbs:Number(f.carbs)
  });
  state.food.push(fromEntry(saved));
  $("foodForm").reset();renderAll();
  toast("Продукт добавлен");
}));

function renderNutrition(){
  const items=state.food.filter(x=>x.date===today());
  const sums={calories:0,protein:0,fat:0,carbs:0};
  items.forEach(x=>Object.keys(sums).forEach(k=>sums[k]+=Number(x[k])||0));

  $("caloriesTotal").textContent=Math.round(sums.calories);
  $("calorieGoalLabel").textContent=`из ${state.calorieGoal} ккал`;
  $("calorieRing").style.setProperty("--progress",
    pct(sums.calories,state.calorieGoal)+"%");

  const totalMacroEnergy=sums.protein*4+sums.fat*9+sums.carbs*4;

  $("macros").innerHTML=[
    ["Белки",sums.protein,4,"var(--green)"],
    ["Жиры",sums.fat,9,"var(--orange)"],
    ["Углеводы",sums.carbs,4,"var(--blue)"]
  ].map(m=>`
    <div class="macro-row">
      <div class="macro-top">
        <span>${m[0]}</span><strong>${m[1].toFixed(1)} г</strong>
      </div>
      <div class="progress">
        <div style="background:${m[3]};
        width:${pct(m[1]*m[2],totalMacroEnergy)}%"></div>
      </div>
    </div>
  `).join("");

  $("foodHistory").innerHTML=items.map(x=>`
    <tr>
      <td>${esc(x.name)}</td><td>${esc(x.meal)}</td>
      <td>${x.calories}</td><td>${x.protein} г</td>
      <td>${x.fat} г</td><td>${x.carbs} г</td>
      <td><button class="btn btn-danger"
      onclick="deleteFood(${x.id})">Удалить</button></td>
    </tr>
  `).join("")||`<tr><td colspan="7" class="empty">
    Добавь первый приём пищи</td></tr>`;
}

const deleteFood=guard(async id=>{
  await api(`/api/food/${id}`,"DELETE");
  state.food=state.food.filter(x=>x.id!==id);
  renderAll();
});

const menus=[
  ["Овсянка с бананом и йогуртом","Курица с гречкой и салатом","Яблоко и орехи","Рыба с картофелем"],
  ["Омлет и цельнозерновой хлеб","Индейка с рисом и овощами","Творог с ягодами","Чечевичный суп"],
  ["Йогурт с овсянкой и фруктами","Говядина с булгуром","Кефир и банан","Курица с овощами"],
  ["Творог и фрукт","Рыба с рисом и салатом","Йогурт и орехи","Омлет с овощами"],
  ["Гречневая каша и яйцо","Паста с курицей и салатом","Яблоко и йогурт","Индейка с картофелем"],
  ["Сырники с ягодами","Рис с фасолью и овощами","Банан и орехи","Рыба с киноа"],
  ["Овсянка с яблоком","Куриный суп и хлеб","Творог с фруктами","Говядина с гречкой"]
];

let selectedDiet="balance";
let selectedDay=0;

function selectDiet(diet){
  selectedDiet=diet;
  selectedDay=0;
  renderMenu();
  $("menuCard").scrollIntoView({behavior:"smooth",block:"center"});
}

function selectDay(i){
  selectedDay=i;
  renderMenu();
}

function renderMenu(){
  const titles={
    balance:"Сбалансированное меню",
    gain:"Меню для набора массы",
    light:"Меню для контроля веса"
  };

  $("dietTitle").textContent=titles[selectedDiet];

  $("dayTabs").innerHTML=["Пн","Вт","Ср","Чт","Пт","Сб","Вс"]
    .map((d,i)=>`<button class="day-tab ${i===selectedDay?"active":""}"
      onclick="selectDay(${i})">${d}</button>`).join("");

  let meals=[...menus[selectedDay]];
  if(selectedDiet==="gain"){
    meals[0]+=", дополнительный тост с сыром";
    meals[2]+=", бутерброд с индейкой";
  }
  if(selectedDiet==="light"){
    meals[1]+=", дополнительные свежие овощи";
    meals[3]+=", овощной салат";
  }

  $("mealMenu").innerHTML=meals.map((m,i)=>`
    <div class="meal">
      <strong>${["ЗАВТРАК","ОБЕД","ПЕРЕКУС","УЖИН"][i]}</strong>
      <p>${m}</p>
    </div>
  `).join("");
}

const recipes=[
  {
    icon:"🥣",name:"Овсянка с бананом",
    ingredients:"Овсяные хлопья 60 г, молоко 200 мл, банан 100 г.",
    instructions:"Свари хлопья в молоке, нарежь банан и добавь в кашу.",
    time:"10 минут"
  },
  {
    icon:"🍗",name:"Курица с рисом",
    ingredients:"Куриное филе 150 г, сухой рис 70 г, овощи 150 г.",
    instructions:"Отвари рис, приготовь курицу до полной готовности, добавь овощи.",
    time:"30 минут"
  },
  {
    icon:"🐟",name:"Рыба с картофелем",
    ingredients:"Рыбное филе 150 г, картофель 200 г, масло 5 г.",
    instructions:"Запеки рыбу и картофель до полной готовности. Добавь зелень.",
    time:"35 минут"
  }
];

function renderRecipes(){
  $("recipes").innerHTML=recipes.map((r,i)=>`
    <article class="card recipe">
      <div class="recipe-visual">${r.icon}</div>
      <div class="recipe-body">
        <span class="tag">${r.time}</span>
        <h3 style="margin-top:12px">${r.name}</h3>
        <p>${r.ingredients}</p>
        <details>
          <summary style="cursor:pointer;color:var(--green);
            font-size:13px;font-weight:700">Как приготовить</summary>
          <p>${r.instructions}</p>
        </details>
      </div>
    </article>
  `).join("");
}

$("bmiForm").addEventListener("submit",e=>{
  e.preventDefault();
  const f=Object.fromEntries(new FormData(e.target));
  const bmi=Number(f.weight)/Math.pow(Number(f.height)/100,2);
  const category=bmi<18.5?"Ниже стандартного диапазона":
    bmi<25?"Стандартный диапазон":
    bmi<30?"Выше стандартного диапазона":
    "Высокое значение ИМТ";
  $("bmiResult").innerHTML=`
    <div class="muted">Твой результат</div>
    <strong>${bmi.toFixed(1)}</strong><p>${category}</p>`;
});

let calculatedCalories=0;

$("calorieForm").addEventListener("submit",e=>{
  e.preventDefault();
  const f=Object.fromEntries(new FormData(e.target));
  const bmr=10*Number(f.weight)+6.25*Number(f.height)
    -5*Number(f.age)+Number(f.sex);
  calculatedCalories=Math.round(bmr*Number(f.activity));

  $("calorieResult").innerHTML=`
    <div class="muted">Поддержание текущего веса</div>
    <strong>${calculatedCalories} ккал</strong>
    <p class="muted">Основной обмен: ${Math.round(bmr)} ккал</p>
    <button class="btn" onclick="useCalorieGoal()">Использовать как цель</button>`;
});

const useCalorieGoal=guard(async()=>{
  if(calculatedCalories<1200 || calculatedCalories>6000){
    toast("Уточни индивидуальную потребность у специалиста");
    return;
  }
  applyProfile(await api("/api/profile","PATCH",{calorie_goal:calculatedCalories}));
  renderAll();
  toast("Цель обновлена");
});

const habits=[
  "Выполнить утреннюю разминку",
  "Поесть регулярно и сбалансированно",
  "Выйти на прогулку",
  "Сделать перерыв от экрана",
  "Следить за водным балансом",
  "Подготовиться ко сну вовремя"
];

function renderHabits(){
  const checked=state.habits[today()]||[];

  $("habitList").innerHTML=habits.map((h,i)=>`
    <div class="habit">
      <input type="checkbox" id="habit-${i}"
        ${checked.includes(i)?"checked":""}
        onchange="toggleHabit(${i},this.checked)">
      <label for="habit-${i}">${h}</label>
    </div>
  `).join("");

  const progress=Math.round(checked.length/habits.length*100);
  $("habitPercent").textContent=progress+"%";
  $("habitRing").style.setProperty("--progress",progress+"%");
}

const toggleHabit=guard(async(i,checked)=>{
  const day=today();
  state.habits[day]=(await api(`/api/habits/${day}/${i}`,"PUT",{done:checked})).completed;
  renderHabits();
});

function renderSettings(){
  const fields=$("settingsForm").elements;
  for(const key of ["name","waterGoal","stepGoal","sleepGoal","calorieGoal"]){
    fields[key].value=state[key];
  }
}

$("settingsForm").addEventListener("submit",guard(async e=>{
  e.preventDefault();
  const f=Object.fromEntries(new FormData(e.target));
  if(!f.name.trim())return;
  applyProfile(await api("/api/profile","PATCH",{
    name:f.name.trim(),water_goal:Number(f.waterGoal),step_goal:Number(f.stepGoal),
    sleep_goal:Number(f.sleepGoal),calorie_goal:Number(f.calorieGoal)
  }));
  renderAll();toast("Настройки сохранены");
}));

function exportData(){
  const blob=new Blob([JSON.stringify(state,null,2)],
    {type:"application/json"});
  const url=URL.createObjectURL(blob);
  const a=document.createElement("a");
  a.href=url;
  a.download=`vitalis-${today()}.json`;
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

const resetData=guard(async()=>{
  if(!confirm("Удалить все измерения, питание, воду и привычки?"))return;
  await api("/api/diary","DELETE");
  await loadState();
  renderAll();
  toast("Данные удалены");
});

function renderAll(){
  setTheme(state.theme);
  showUser(state.name);
  renderDashboard();
  renderHealth();
  renderNutrition();
  renderMenu();
  renderRecipes();
  renderHabits();
  renderSettings();
}

guard(async()=>{
  if(!requireLogin())return;
  await loadState();
  const page=location.hash.slice(1);
  navigate(document.querySelector(`.nav-btn[data-page="${CSS.escape(page)}"]`)?page:"dashboard");
})();

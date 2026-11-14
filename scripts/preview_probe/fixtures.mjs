// Synthetic fixtures shared by both candidates. Never use user/provider content here.
export const fixtures = {
    calculator: {html:'<label>Amount<input id="amount" type="number" value="5"></label><button id="calculate">Double</button><p id="result">0</p>',
        script:'document.getElementById("calculate").addEventListener("click",()=>{document.getElementById("result").textContent=String(Number(document.getElementById("amount").value)*2);});'},
    expenses: {html:'<label>Category<input id="category" value="all"></label><p id="total">0</p>',
        script:'const expenses=[{category:"food",amount:12},{category:"travel",amount:30},{category:"food",amount:8}]; document.getElementById("category").addEventListener("input",()=>{const c=document.getElementById("category").value;document.getElementById("total").textContent=String(expenses.filter(x=>c==="all"||x.category===c).reduce((a,x)=>a+x.amount,0));});'},
    sorting: {html:'<button id="start">Start</button><button id="step">Step</button><button id="reset">Reset</button><p id="values">3,1,2</p><canvas id="bars" width="200" height="100"></canvas>',
        script:'let values=[3,1,2]; const draw=()=>{document.getElementById("values").textContent=values.join(",");const c=document.getElementById("bars").getContext("2d");c.clearRect(0,0,200,100);values.forEach((v,i)=>c.fillRect(i*40,100-v*20,30,v*20));};const step=()=>{for(let i=0;i<values.length-1;i++)if(values[i]>values[i+1]){[values[i],values[i+1]]=[values[i+1],values[i]];break;}draw();};document.getElementById("step").addEventListener("click",step);document.getElementById("start").addEventListener("click",()=>{step();setTimeout(step,16);});document.getElementById("reset").addEventListener("click",()=>{values=[3,1,2];draw();});draw();'}
};

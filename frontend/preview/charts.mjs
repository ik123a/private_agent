/* Trusted Chart.js adapter. Guest input is data, never library configuration. */
import {Chart,BarController,LineController,ScatterController,BarElement,LineElement,PointElement,CategoryScale,LinearScale,Tooltip} from 'chart.js';
import schemas from './visual-schema.js';
Chart.register(BarController,LineController,ScatterController,BarElement,LineElement,PointElement,CategoryScale,LinearScale,Tooltip);
const palette=['#7760b6','#2b8b83','#b66a43','#577daa','#aa6287','#7a873c','#8b6b50','#5f7790'];
const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
export function createChart(container,input,onSelect=()=>{}){
    let data=schemas.validateChart(input),closed=false;
    const host=make('section'),legend=make('div'),plot=make('div'),canvas=make('canvas'),picker=make('select'),status=make('p');
    host.setAttribute('aria-label','Interactive chart');plot.style.height='320px';plot.style.position='relative';plot.style.maxWidth='100%';
    canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Chart. Use the legend and point selector for keyboard interaction.');
    picker.setAttribute('aria-label','Select chart point');status.setAttribute('role','status');status.textContent='Choose a point or hover over the chart.';
    plot.append(canvas);host.append(legend,plot,picker,status);container.replaceChildren(host);
    const selection=(series,index)=>{const value=data.series[series]?.values[index];if(value===undefined)return;
        status.textContent=data.series[series].label+' · '+(data.kind==='scatter'?value.x+', '+value.y:data.labels[index]+': '+value);onSelect({series,index});};
    const datasets=()=>data.series.map((s,i)=>({label:s.label,data:s.values.map(v=>typeof v==='number'?v:{x:v.x,y:v.y}),backgroundColor:palette[i],borderColor:palette[i],borderWidth:2,pointRadius:4}));
    const chart=new Chart(canvas,{type:data.kind,data:{labels:data.labels.slice(),datasets:datasets()},options:{responsive:true,maintainAspectRatio:false,animation:false,devicePixelRatio:1,
        plugins:{legend:{display:false},tooltip:{enabled:true}},scales:{y:{beginAtZero:data.kind!=='scatter'}},
        onClick:(_event,points)=>{if(points.length)selection(points[0].datasetIndex,points[0].index);},
        onHover:(_event,points)=>{if(points.length){const {datasetIndex:s,index:i}=points[0];status.textContent=data.series[s].label+' · '+(data.kind==='scatter'?data.series[s].values[i].x+', '+data.series[s].values[i].y:data.labels[i]+': '+data.series[s].values[i]);}}}});
    function controls(){
        legend.replaceChildren();picker.replaceChildren();const empty=make('option','Select a point');empty.value='';picker.append(empty);
        data.series.forEach((s,series)=>{
            const b=make('button',s.label);b.type='button';b.setAttribute('aria-label','Toggle '+s.label);b.setAttribute('aria-pressed','true');b.style.margin='4px';
            b.addEventListener('click',()=>{const show=!chart.isDatasetVisible(series);chart.setDatasetVisibility(series,show);chart.update('none');b.setAttribute('aria-pressed',String(show));});legend.append(b);
            s.values.forEach((v,index)=>{const option=make('option',s.label+', '+(data.kind==='scatter'?v.x+', '+v.y:data.labels[index]+': '+v));option.value=series+':'+index;picker.append(option);});
        });
    }
    picker.addEventListener('change',()=>{if(picker.value){const [s,i]=picker.value.split(':').map(Number);selection(s,i);}});controls();
    return {
        update(value){if(closed)throw Error('UNSUPPORTED_API');data=schemas.validateChart(value);chart.config.type=data.kind;chart.data={labels:data.labels.slice(),datasets:datasets()};chart.update('none');controls();status.textContent='Chart updated.';},
        exportPNG(){if(closed)throw Error('UNSUPPORTED_API');const value=canvas.toDataURL('image/png');if(value.length>1500000)throw Error('CONTENT_LIMIT');return value;},
        destroy(){if(closed)return;closed=true;chart.destroy();host.remove();}
    };
}

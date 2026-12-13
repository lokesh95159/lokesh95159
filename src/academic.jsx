import React, {useEffect,useState} from 'react';
import {createRoot} from 'react-dom/client';
import MagicBento from './MagicBento.jsx';
import BranchedMenu from './BranchedMenu.jsx';
import metrics from './metrics.json';

const groups = [
 {label:'GitHub activity', children:[{value:'analytics',label:'Contribution dashboard'},{value:'streaks',label:'Streaks & activity'},{value:'dna',label:'Professional DNA'}]},
 {label:'Research',children:[{value:'publications',label:'Publications'},{value:'research',label:'Project portfolio'}]},
 {label:'Academic identity',children:[{value:'home',label:'Overview'},{value:'about',label:'Qualifications'},{value:'teaching',label:'Teaching'}]},
 {label:'More',children:[{value:'skills',label:'Technology stack'},{value:'connect',label:'Collaborate'}]}
];
const format = value => typeof value === 'number' && Number.isFinite(value) ? value.toLocaleString('en-IN') : '—';
const links={repositories:'https://github.com/lokesh95159?tab=repositories',followers:'https://github.com/lokesh95159?tab=followers',discussion_threads:'https://github.com/search?q=commenter%3Alokesh95159&type=issues'};
function MetricArtwork({id,value}) {
 const isStreak=id.includes('streak');
 return <div className="real-metric-art"><strong>{format(value)}{isStreak && typeof value==='number' && <small> days</small>}</strong><svg width="42" height="42" viewBox="0 0 42 42" aria-hidden="true"><rect x="1" y="1" width="40" height="40" rx="12" fill="none" stroke="currentColor" opacity=".22"/><path d={isStreak?'M21 8C16 15 10 19 12 26a9 9 0 0018 0c1-5-3-9-5-11 0 5-2 6-3 6 1-6-1-10-1-13Z':'M9 29h24M12 25v-6m6 6V14m6 11V11m6 14V17'} fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"/></svg></div>;
}
function Dashboard(){
 const [data,setData]=useState(()=>window.__profileAnalytics||{});
 const [motion,setMotion]=useState(()=>!matchMedia('(prefers-reduced-motion: reduce)').matches && !document.body.classList.contains('effects-off'));
 useEffect(()=>{const receive=e=>setData(e.detail||{});const change=e=>setMotion(e.detail);window.addEventListener('profile-analytics',receive);window.addEventListener('portfolio-motion',change);if(window.__profileAnalytics)setData(window.__profileAnalytics);return()=>{window.removeEventListener('profile-analytics',receive);window.removeEventListener('portfolio-motion',change);};},[]);
 useEffect(()=>{document.getElementById('analytics-fallback').hidden=true;document.getElementById('bento-runtime-status').hidden=true;},[]);
 const items=metrics.map((m,index)=>({id:m.id,label:`GITHUB / ${String(index+1).padStart(2,'0')}`,title:m.title,description:m.description,visual:<MetricArtwork id={m.id} value={data[m.id]}/>,href:links[m.id],colSpan:index===0||index===1?2:1}));
 return <MagicBento items={items} columns={4} rowHeight={200} gap={12} radius={20} theme="dark" glowColor="#f4f4f5" enableBorderGlow={true} enableSpotlight={true} spotlightRadius={300} enableStars={false} particleCount={24} enableTilt={false} enableMagnetism={false} clickEffect={true} textAutoHide={true} intro={true} disableAnimations={!motion}/>;
}
function Sidebar(){useEffect(()=>{document.querySelectorAll('[data-menu-fallback]').forEach(el=>el.hidden=true);},[]);return <BranchedMenu items={groups} defaultOpen={[0,1,2]} defaultActive="analytics" onSelect={value=>{const section=document.getElementById(value);if(section){history.replaceState(null,'','#'+value);section.scrollIntoView({behavior:document.body.classList.contains('effects-off')?'instant':'smooth'});}}} color="#f5f5f5" accentColor="#f5f5f5" lineColor="#3f3f46" width={240} rowHeight={36} indent={40} trunk={14} radius={10} lineWidth={1.5} fontSize={14} drawDuration={400} foldDuration={300}/>;}
createRoot(document.getElementById('magic-bento-root')).render(<Dashboard/>);
createRoot(document.getElementById('branched-react-root')).render(<Sidebar/>);

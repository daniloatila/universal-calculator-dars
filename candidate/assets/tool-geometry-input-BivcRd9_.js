import{c as e,t}from"./locale-format-DoeAIEtf.js";var n=[`rectangle`,`circle`,`triangle`,`polygon`,`sphere`,`cylinder`,`cone`,`prism`,`distance`,`angle`,`segments`],r=[`u`,`mm`,`cm`,`m`,`km`,`in`,`ft`,`yd`,`mi`],i={rectangle:[`width`,`length`],circle:[`radius`],triangle:[`sideA`,`sideB`,`sideC`],polygon:[],sphere:[`radius`],cylinder:[`radius`,`height`],cone:[`radius`,`height`],prism:[`height`],distance:[],angle:[],segments:[]},a=new Set([`polygon`,`prism`,`distance`,`angle`,`segments`]),o={rectangle:{dimensions:{width:`3`,length:`4`}},circle:{dimensions:{radius:`2`}},triangle:{dimensions:{sideA:`3`,sideB:`4`,sideC:`5`}},polygon:{dimensions:{},coordinates:`0 0
4 0
4 3
0 3`},sphere:{dimensions:{radius:`3`}},cylinder:{dimensions:{radius:`2`,height:`3`}},cone:{dimensions:{radius:`3`,height:`4`}},prism:{dimensions:{height:`2`},coordinates:`0 0
3 0
0 4`},distance:{dimensions:{},coordinates:`0 0
3 4`},angle:{dimensions:{},coordinates:`1 0
0 0
0 1`},segments:{dimensions:{},coordinates:`0 0
4 4
0 4
4 0`}};function s(n){return e(n.text.trim(),t(n))}function c(n){if(!n)return``;let r=t(n);return n.text.split(/([;؛；])/u).map((t,n)=>n%2?`;`:e(t,r)).join(``)}function l(e,t,n){let r=i[e].map(e=>{let r=t.dimensions[e];return r&&n===`canonical`?s(r):r?.text.trim()??``}).join(` `);if(!a.has(e))return r;let o=(n===`canonical`?c(t.coordinates):t.coordinates?.text??``).trim();return e===`prism`?`${o}|${r}`:o}export{s as a,r as c,l as i,i as n,c as o,o as r,n as s,a as t};
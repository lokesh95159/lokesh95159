import {build} from 'esbuild';
import {readFile,writeFile} from 'node:fs/promises';
await build({entryPoints:['src/academic.jsx'],bundle:true,minify:true,format:'esm',jsx:'automatic',target:['es2022','safari16'],outfile:'docs/generated/academic.js',legalComments:'linked',define:{'process.env.NODE_ENV':'"production"'}});
const css=await readFile('docs/generated/academic.css','utf8');
const path='docs/index.html';
let html=await readFile(path,'utf8');
if(!html.includes('href="generated/academic.css"'))html=html.replace('</head>','<link rel="stylesheet" href="generated/academic.css"></head>');
await writeFile(path,html);
console.log('Exact MagicBento and BranchedMenu bundled. Publish docs/.');

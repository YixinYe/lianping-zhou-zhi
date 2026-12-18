(()=>{const q=document.querySelector('#filter'); if(!q)return;
const label=document.querySelector('#count');const boxes=[...document.querySelectorAll('.volume')];q.closest('label').hidden=false;
const src='連縣術圖志殿關與選學橋國會遺藝産詩據書傳顏臺鄉禮門廟馬龍聖嶺巖踪濟',dst='连县术图志殿关与选学桥国会遗艺产诗据书传颜台乡礼门庙马龙圣岭岩踪济';
const map=new Map([...src].map((c,i)=>[c,dst[i]]));const norm=s=>[...s.toLowerCase().normalize('NFKC')].map(c=>map.get(c)||c).join('').replace(/[\s·、，。｜《》]/g,'');
q.addEventListener('input',()=>{const key=norm(q.value);let count=0;for(const box of boxes){let hits=0;for(const li of box.querySelectorAll('li')){li.hidden=!!key&&!norm(li.dataset.keys+' '+li.textContent).includes(key);if(!li.hidden)hits++;}box.hidden=hits===0;count+=hits;}label.textContent=key?('找到 '+count+' 个阅读单元'):'全书 80 个阅读单元';});
})();

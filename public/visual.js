document.addEventListener('error',e=>{if(e.target.matches?.('.cardart img')){const p=e.target.parentElement;e.target.remove();p.textContent='Image unavailable'}},true);document.addEventListener('click',e=>{if(!e.target.matches('.detailgrid .cardart img'))return;const d=document.createElement('dialog'),b=document.createElement('button'),i=e.target.cloneNode();b.textContent='Close ×';b.onclick=()=>d.close();d.append(b,i);document.body.append(d);d.addEventListener('close',()=>d.remove());d.showModal()});
;(async()=>{const tiles=document.querySelectorAll('[data-collections] a');if(!tiles.length)return;try{const r=await fetch('/catalog.json');if(!r.ok)return;const data=await r.json();for(const a of tiles){const path=new URL(a.href).pathname;const cards=data.filter(x=>x.url.startsWith(path));const preferred={'/cards/kpop-demon-hunters/':'KPDH01-CR-001'}[path];const candidates=cards.filter(x=>x.image).sort((a,b)=>Number(b.number===preferred)-Number(a.number===preferred));const label=a.querySelector('span');if(label&&cards.length)label.textContent=`${cards.length.toLocaleString()} entries →`;if(!candidates.length)continue;const i=document.createElement('img');i.className='cover';i.alt='';i.loading='lazy';i.referrerPolicy='no-referrer';let n=0;i.onerror=()=>{if(++n<Math.min(5,candidates.length))i.src=candidates[n].image;else i.remove()};i.src=candidates[0].image;a.prepend(i)}}catch{}})();

;(()=>{const s=document.createElement('script');s.src='/localization.js';document.head.append(s)})();

;(()=>{
const email='support@kayouexchange.com';
const labels={en:['Contact Us','Email our support team.','Copy email address','Open Gmail','Open email app','Close','Copied!','Select and copy the address.'],es:['Contáctanos','Escribe a nuestro equipo de soporte.','Copiar correo','Abrir Gmail','Abrir aplicación de correo','Cerrar','¡Copiado!','Selecciona y copia la dirección.'],pt:['Fale conosco','Envie um e-mail à nossa equipe de suporte.','Copiar e-mail','Abrir Gmail','Abrir aplicativo de e-mail','Fechar','Copiado!','Selecione e copie o endereço.'],fr:['Contactez-nous','Écrivez à notre équipe d’assistance.','Copier l’adresse','Ouvrir Gmail','Ouvrir la messagerie','Fermer','Copié !','Sélectionnez et copiez l’adresse.']};
document.addEventListener('click',e=>{
 const a=e.target.closest?.('a[href="mailto:'+email+'"]');if(!a||a.closest('.kx-contact-dialog'))return;e.preventDefault();
 const t=labels[document.documentElement.lang.split('-')[0]]||labels.en;
 const d=document.createElement('dialog');d.className='kx-contact-dialog';d.setAttribute('aria-labelledby','kx-contact-title');
 const h=document.createElement('h2');h.id='kx-contact-title';h.textContent=t[0];
 const p=document.createElement('p');p.textContent=t[1];
 const field=document.createElement('input');field.value=email;field.readOnly=true;field.setAttribute('aria-label','Email');field.dir='ltr';
 const copy=document.createElement('button');copy.type='button';copy.textContent=t[2];
 const status=document.createElement('p');status.setAttribute('role','status');
 copy.onclick=async()=>{try{await navigator.clipboard.writeText(email);status.textContent=t[6]}catch{field.focus();field.select();status.textContent=t[7]}};
 const gmail=document.createElement('a');gmail.href='https://mail.google.com/mail/?view=cm&fs=1&to='+encodeURIComponent(email);gmail.target='_blank';gmail.rel='noopener noreferrer';gmail.textContent=t[3];
 const mail=document.createElement('a');mail.href='mailto:'+email;mail.textContent=t[4];
 const close=document.createElement('button');close.type='button';close.textContent=t[5];close.onclick=()=>d.close();
 d.append(h,p,field,copy,gmail,mail,close,status);document.body.append(d);d.addEventListener('close',()=>{d.remove();a.focus()});d.showModal();close.focus();
});})();

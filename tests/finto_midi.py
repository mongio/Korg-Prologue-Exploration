"""Porte MIDI finte per le prove nel browser: ogni messaggio passa allo strumento virtuale."""
FAKE='''
(()=>{const mk=(id,name,type,cable)=>({id,name,type,cable,state:'connected',connection:'open',open(){return Promise.resolve(this)},onmidimessage:null,
 send(m){window.bootMidi(this.cable,[...m]).then(rs=>{for(const [c,b] of rs)for(const p of A.inputs.values())if(p.cable===c&&p.state==='connected')p.onmidimessage?.({data:Uint8Array.from(b)})})}});
 const N=window.__nomi; const A={sysexEnabled:true,onstatechange:null,inputs:new Map(),outputs:new Map()};
 N.i.forEach((n,k)=>A.inputs.set('i'+k,mk('i'+k,n,'input',k)));N.o.forEach((n,k)=>A.outputs.set('o'+k,mk('o'+k,n,'output',k)));
 A.outputs.set('x',mk('x','IAC Driver Bus 1','output',9));
 window.__A=A;window.__stacca=()=>{for(const p of [...A.inputs.values(),...A.outputs.values()])if(/prologue/i.test(p.name)){p.state='disconnected';A.onstatechange?.({port:p})}};
 window.__attacca=()=>{for(const p of [...A.inputs.values(),...A.outputs.values()]){p.state='connected';A.onstatechange?.({port:p})}};
 navigator.requestMIDIAccess=async()=>A})();'''
MAC={'i':['prologue MIDI IN','prologue KBD/KNOB'],'o':['prologue MIDI OUT','prologue SOUND']}
ALT={'i':['prologue Version up mode Port 1','prologue Version up mode Port 2'],'o':['prologue Version up mode Port 1','prologue Version up mode Port 2']}

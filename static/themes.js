// Seasonal looks for the jukebox, the TV screen and the admin page's theme picker. All the art is drawn here.
(function(){
const eyes=(x1,x2,y,r=2.6)=>`<circle cx="${x1}" cy="${y}" r="${r}" fill="#2b2230"/><circle cx="${x2}" cy="${y}" r="${r}" fill="#2b2230"/><circle cx="${x1+.9}" cy="${y-.9}" r=".9" fill="#fff"/><circle cx="${x2+.9}" cy="${y-.9}" r=".9" fill="#fff"/>`;
const cheeks=(x1,x2,y,c='#ff9d9d')=>`<circle cx="${x1}" cy="${y}" r="4" fill="${c}" opacity=".7"/><circle cx="${x2}" cy="${y}" r="4" fill="${c}" opacity=".7"/>`;
const smile=(x,y,w=8,c='#2b2230')=>`<path d="M${x-w} ${y}Q${x} ${y+w} ${x+w} ${y}" fill="none" stroke="${c}" stroke-width="2.4" stroke-linecap="round"/>`;
const egg=(a,b,c)=>`<path d="M50 6C72 6 88 42 88 62A38 34 0 0 1 12 62C12 42 28 6 50 6Z" fill="${a}"/><path d="M17 44l11-9 11 9 11-9 11 9 11-9 11 9 2 9-13-8-11 9-11-9-11 9-11-9-13 8z" fill="${b}"/><circle cx="28" cy="70" r="6" fill="${c}"/><circle cx="50" cy="76" r="6" fill="${c}"/><circle cx="72" cy="70" r="6" fill="${c}"/>`;
const balloon=c=>`<ellipse cx="50" cy="38" rx="28" ry="34" fill="${c}"/><path d="M44 70h12l-6-8z" fill="${c}"/><path d="M50 71q-9 10 0 18t0 11" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="2"/><ellipse cx="39" cy="26" rx="6" ry="10" fill="#fff" opacity=".4"/>`;
const heart=c=>`<path d="M50 88C10 58 8 34 20 22c12-11 26-4 30 9 4-13 18-20 30-9 12 12 10 36-30 66z" fill="${c}"/><path d="M26 32c3-6 9-7 13-4" stroke="#fff" stroke-width="5" stroke-linecap="round" fill="none" opacity=".6"/>`;
const conf=c=>`<rect x="25" y="35" width="50" height="28" rx="4" fill="${c}"/>`;
const ART={
santa:`<path d="M14 100c2-24 18-32 36-32s34 8 36 32z" fill="#d8262f"/><rect x="44" y="70" width="12" height="30" fill="#fff"/><rect x="16" y="90" width="68" height="7" fill="#2b2230"/><rect x="42" y="88" width="16" height="11" rx="2" fill="#f5c451"/><circle cx="50" cy="48" r="23" fill="#ffd9bd"/><path d="M26 48c-4 26 10 36 24 36s28-10 24-36c-5 9-12 11-24 11s-19-2-24-11z" fill="#fff"/><path d="M50 58c-5-4-15-3-17 4 6 4 13 2 17-2 4 4 11 6 17 2-2-7-12-8-17-4z" fill="#f1f1f6"/><path d="M27 34C30 10 56 2 82 22l-6 4c-4 0-4 4-3 8z" fill="#d8262f"/><rect x="23" y="29" width="54" height="11" rx="5.5" fill="#fff"/><circle cx="84" cy="25" r="7" fill="#fff"/>${eyes(42,58,47)}<circle cx="50" cy="54" r="4" fill="#f29a86"/>${cheeks(35,65,54)}<path d="M45 66q5 5 10 0" fill="#b3262e"/>`,
elf:`<path d="M22 100c2-22 14-28 28-28s26 6 28 28z" fill="#2ba84a"/><path d="M30 76l8 9 6-7 6 8 6-8 6 7 8-9-8-5H38z" fill="#d8262f"/><path d="M27 50L8 40c1 12 8 18 20 18zM73 50l19-10c-1 12-8 18-20 18z" fill="#ffd0ac"/><circle cx="50" cy="51" r="23" fill="#ffd9bd"/><path d="M27 42C30 18 46 6 74 4c-4 6-6 10-5 14 3 6 5 14 5 24z" fill="#2ba84a"/><path d="M25 37h50v9q-6 5-12.500 0-6 5-12.500 0-6 5-12.500 0-6 5-12.500 0z" fill="#d8262f"/><circle cx="76" cy="5" r="5" fill="#f5c451"/>${eyes(42,58,54)}${cheeks(35,65,61)}${smile(50,61,8)}<circle cx="50" cy="58" r="2.500" fill="#f29a86"/>`,
reindeer:`<path d="M34 26C24 22 20 12 22 4M28 18L16 16M66 26c10-4 14-14 12-22M72 18l12-2" stroke="#8a5a33" stroke-width="5" stroke-linecap="round" fill="none"/><path d="M26 42L8 34c0 12 8 17 20 17zM74 42l18-8c0 12-8 17-20 17z" fill="#a56b3d"/><path d="M28 100c0-14 8-20 22-20s22 6 22 20z" fill="#a56b3d"/><path d="M27 42c0-14 10-20 23-20s23 6 23 20c0 22-8 46-23 46S27 64 27 42z" fill="#b97a48"/><ellipse cx="50" cy="70" rx="17" ry="16" fill="#e8c39c"/>${eyes(40,60,46,3.200)}<circle cx="50" cy="63" r="8" fill="#e8323c"/><circle cx="47" cy="60" r="2.400" fill="#fff" opacity=".8"/>${smile(50,75,7)}<path d="M30 89q20 10 40 0v8q-20 9-40 0z" fill="#d8262f"/><circle cx="50" cy="96" r="4" fill="#f5c451"/>`,
snowman:`<circle cx="50" cy="78" r="24" fill="#f4f8ff"/><circle cx="50" cy="42" r="19" fill="#fff"/><path d="M27 72L8 58M12 66l-8 0M73 72l19-14M88 66h8" stroke="#8a5a33" stroke-width="3.500" stroke-linecap="round"/><rect x="32" y="22" width="36" height="6" rx="2" fill="#2b2230"/><rect x="38" y="4" width="24" height="20" rx="2" fill="#2b2230"/><rect x="38" y="16" width="24" height="5" fill="#d8262f"/><path d="M32 55q18 9 36 0v7q-18 9-36 0z" fill="#d8262f"/><path d="M60 60l9 17-9 1-6-16z" fill="#b81f28"/>${eyes(43,57,38)}<path d="M50 42l17 5-17 3z" fill="#ff8c2e"/>${smile(48,49,5)}<circle cx="50" cy="76" r="2.500" fill="#2b2230"/><circle cx="50" cy="87" r="2.500" fill="#2b2230"/>`,
tree:`<rect x="43" y="82" width="14" height="16" fill="#8a5a33"/><path d="M50 10l24 30H62l18 22H66l22 24H12l22-24H20l18-22H26z" fill="#1f8f4a"/><path d="M50 0l4 8 9 1-6 6 1 9-8-4-8 4 1-9-6-6 9-1z" fill="#f5c451"/><circle cx="42" cy="38" r="4" fill="#e8323c"/><circle cx="60" cy="50" r="4" fill="#5cc8ff"/><circle cx="36" cy="62" r="4" fill="#f5c451"/><circle cx="54" cy="72" r="4" fill="#e8323c"/><circle cx="74" cy="78" r="4" fill="#c77dff"/><circle cx="28" cy="79" r="4" fill="#5cc8ff"/>`,
flake:`<g stroke="#fff" stroke-width="6" stroke-linecap="round">${[0,60,120].map(a=>`<g transform="rotate(${a} 50 50)"><path d="M50 8v84M50 22l-11-9M50 22l11-9M50 78l-11 9M50 78l11 9"/></g>`).join('')}</g>`,
dot:`<circle cx="50" cy="50" r="28" fill="#fff"/>`,
sleigh:`<path d="M10 62c0 12 10 14 20 14h54" fill="none" stroke="#f5c451" stroke-width="4" stroke-linecap="round"/><path d="M12 30c4 0 8 4 9 10h32c6 0 6-12 14-12 4 0 5 4 2 7-3 4-2 8-4 16-2 10-8 14-18 14H28C16 65 12 48 12 30z" fill="#d8262f"/><path d="M24 40c-4-16 12-26 20-14 4 4 4 10 2 14z" fill="#b98a4e"/><circle cx="58" cy="24" r="9" fill="#ffd9bd"/><path d="M49 24c-1 12 4 16 9 16s10-4 9-16c-5 6-13 6-18 0z" fill="#fff"/><path d="M49 18c2-12 16-14 22-4l-3 4z" fill="#d8262f"/><rect x="47" y="16" width="21" height="4" rx="2" fill="#fff"/><path d="M70 38Q100 30 124 40M124 40h44" stroke="#f5c451" stroke-width="1.600" fill="none"/>${[112,152].map(x=>`<g transform="translate(${x} 0)"><ellipse cx="14" cy="44" rx="16" ry="8" fill="#a56b3d"/><path d="M4 50L-2 66M12 51l4 15M22 50l8 14M27 48l10 10" stroke="#a56b3d" stroke-width="3.500" stroke-linecap="round"/><path d="M24 42l6-16h10l3 7-9 3-3 10z" fill="#b97a48"/><path d="M31 26l-3-12M29 18l-6-4M36 26l3-12M38 18l6-4" stroke="#8a5a33" stroke-width="2.400" stroke-linecap="round"/><circle cx="43" cy="32" r="${x>120?3:2}" fill="${x>120?'#ff3b46':'#2b2230'}"/></g>`).join('')}`,
bunny:`<path d="M34 40C22 22 22 4 31 2s16 16 14 36zM66 40C78 22 78 4 69 2S53 18 55 38z" fill="#f3e6da"/><path d="M36 34C29 20 29 9 32 8s9 12 8 26zM64 34c7-14 7-25 4-26s-9 12-8 26z" fill="#ffb3c6"/><path d="M24 100c0-18 10-26 26-26s26 8 26 26z" fill="#f3e6da"/><ellipse cx="50" cy="95" rx="14" ry="13" fill="#fff"/><circle cx="50" cy="55" r="25" fill="#f8eee5"/>${eyes(41,59,52,3.200)}${cheeks(33,67,61,'#ffb3c6')}<path d="M46 58h8l-4 5z" fill="#ff7d9c"/><path d="M50 63v3M50 66q-4 4-7 1M50 66q4 4 7 1" stroke="#2b2230" stroke-width="2" fill="none" stroke-linecap="round"/><rect x="46.500" y="68" width="7" height="6" rx="1.500" fill="#fff" stroke="#d9cfc6"/><path d="M28 58l-14-3M28 62l-14 2M72 58l14-3M72 62l14 2" stroke="#cbb9a8" stroke-width="1.600"/>`,
chick:`<path d="M42 92l-5 7M42 92v8M58 92l5 7M58 92v8" stroke="#ff8c2e" stroke-width="3.500" stroke-linecap="round"/><path d="M50 14l-4-10 5 5 3-8 1 13z" fill="#ffc93c"/><circle cx="50" cy="55" r="39" fill="#ffd94a"/><path d="M12 56C0 60 2 76 16 76zM88 56c12 4 10 20-4 20z" fill="#ffc21f"/>${eyes(38,62,46,3.600)}${cheeks(29,71,57,'#ff9d5c')}<path d="M42 54h16l-8 10z" fill="#ff8c2e"/>`,
lamb:`<path d="M36 82v16M64 82v16" stroke="#4a4050" stroke-width="7" stroke-linecap="round"/>${[[28,60],[40,48],[60,48],[72,60],[66,76],[50,80],[34,76],[50,62]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="17" fill="#fff"/>`).join('')}<path d="M30 40L12 38c2 9 10 12 19 9zM70 40l18-2c-2 9-10 12-19 9z" fill="#5a4e62"/><ellipse cx="50" cy="44" rx="19" ry="21" fill="#6d6076"/><circle cx="42" cy="25" r="9" fill="#fff"/><circle cx="54" cy="22" r="10" fill="#fff"/><circle cx="64" cy="28" r="7" fill="#fff"/><circle cx="43" cy="43" r="4" fill="#fff"/><circle cx="57" cy="43" r="4" fill="#fff"/>${eyes(43,57,43,2.400)}${smile(50,53,5,'#fff')}`,
egg1:egg('#ff8fb8','#fff3a8','#7ad7f0'),egg2:egg('#8fd3ff','#ffffff','#ff9ecb'),egg3:egg('#c9a6ff','#b8f2c0','#ffe066'),
flower:`${[0,60,120,180,240,300].map(a=>`<ellipse cx="50" cy="24" rx="13" ry="22" fill="#ffd94a" transform="rotate(${a} 50 50)"/>`).join('')}<circle cx="50" cy="50" r="17" fill="#ff9f1c"/><circle cx="50" cy="50" r="9" fill="#e07b00"/>`,
pumpkin:`<path d="M46 24c0-10 4-14 12-18l4 5c-6 3-7 7-7 13z" fill="#4f8a3a"/><ellipse cx="26" cy="60" rx="22" ry="32" fill="#f07818"/><ellipse cx="74" cy="60" rx="22" ry="32" fill="#f07818"/><ellipse cx="50" cy="60" rx="24" ry="37" fill="#ff9130"/><path d="M24 48l18 6-18 7zM76 48l-18 6 18 7z" fill="#3b1a05"/><path d="M22 70q28 26 56 0l-9 1-4 7-6-5-5 9-6-6-6 6-5-9-6 5-3-7z" fill="#3b1a05"/><path d="M50 58l4 7h-8z" fill="#3b1a05"/>`,
ghost:`<path d="M16 96V46a34 40 0 0 1 68 0v50l-11-10-11 10-12-10-12 10-11-10z" fill="#f6f3ff"/><ellipse cx="38" cy="44" rx="6" ry="8" fill="#2b2230"/><ellipse cx="62" cy="44" rx="6" ry="8" fill="#2b2230"/><circle cx="40" cy="41" r="2" fill="#fff"/><circle cx="64" cy="41" r="2" fill="#fff"/><ellipse cx="50" cy="62" rx="7" ry="9" fill="#2b2230"/>${cheeks(28,72,56,'#ffb3d1')}`,
witchcat:`<path d="M26 100c0-22 10-30 24-30s24 8 24 30z" fill="#2e2540"/><path d="M27 46l-3-22 17 10zM73 46l3-22-17 10z" fill="#2e2540"/><circle cx="50" cy="54" r="25" fill="#3a3052"/><ellipse cx="40" cy="52" rx="6.500" ry="7.500" fill="#c8f04a"/><ellipse cx="60" cy="52" rx="6.500" ry="7.500" fill="#c8f04a"/><ellipse cx="40" cy="52" rx="2" ry="6" fill="#111"/><ellipse cx="60" cy="52" rx="2" ry="6" fill="#111"/><path d="M46 62h8l-4 4z" fill="#ff8fb8"/><path d="M50 66q-4 5-8 2M50 66q4 5 8 2M28 62l-14-2M28 66l-13 4M72 62l14-2M72 66l13 4" stroke="#e8e0ff" stroke-width="1.600" fill="none" stroke-linecap="round"/><ellipse cx="50" cy="32" rx="32" ry="6" fill="#6b3fa0"/><path d="M32 31L54 0l14 31z" fill="#7d4bbb"/><path d="M34 27h32l2 5H31z" fill="#ff9130"/>`,
bat:`<path d="M50 42c5-6 9-8 9-14l5 7c14-14 28-10 36-2-8 1-10 6-10 12-7-3-12 0-14 6-6-3-11 0-14 7-4 6-8 9-12 9s-8-3-12-9c-3-7-8-10-14-7-2-6-7-9-14-6 0-6-2-11-10-12 8-8 22-12 36 2l5-7c0 6 4 8 9 14z" fill="#8b6bc9"/><circle cx="45" cy="50" r="2.600" fill="#fff"/><circle cx="55" cy="50" r="2.600" fill="#fff"/><path d="M46 57l2 4 2-4 2 4 2-4z" fill="#fff"/>`,
candy:`<path d="M30 50L8 32v36zM70 50l22-18v36z" fill="#ffd166"/><circle cx="50" cy="50" r="24" fill="#ff6b6b"/><path d="M38 30q14 20 0 40M52 27q14 23 0 46" stroke="#fff" stroke-width="6" fill="none"/>`,
rocket:`<path d="M58 92L70 60" stroke="#c9a06a" stroke-width="4" stroke-linecap="round"/><path d="M36 74l12-40 22 7-12 40z" fill="#e8323c"/><path d="M45 42l22 7-3 9-22-7z" fill="#f5c451"/><path d="M48 34L66 8l4 33z" fill="#5cc8ff"/><path d="M40 78l-8 16 10-6 4 10 5-15z" fill="#ff9f1c"/>`,
spark:`<path d="M50 4l9 32 33-10-24 24 24 24-33-10-9 32-9-32L8 74l24-24L8 26l33 10z" fill="#ffd94a"/>`,
guy:`<path d="M50 98L30 62M50 98l20-36" stroke="#8a5a33" stroke-width="7" stroke-linecap="round"/><path d="M50 8c4 14 24 24 24 48a24 26 0 0 1-48 0c0-12 7-16 9-26 5 3 6 8 6 12 6-8 11-20 9-34z" fill="#ff7a1a"/><path d="M50 36c3 9 13 14 13 27a13 15 0 0 1-26 0c0-9 10-15 13-27z" fill="#ffd94a"/>${eyes(44,56,62)}${smile(50,68,5)}`,
hedgehog:`<path d="M6 82C2 46 28 24 54 30c22 5 34 24 34 44l-8 12H14z" fill="#7a5236"/><path d="M12 60l-9-6M18 46l-8-9M29 36l-4-11M43 30l-1-12M57 31l5-11M69 38l9-8" stroke="#7a5236" stroke-width="7" stroke-linecap="round"/><path d="M52 86c-4-18 4-32 18-32 14 0 20 12 28 20-2 8-8 12-16 12z" fill="#f1cfa6"/><circle cx="98" cy="74" r="4.500" fill="#2b2230"/><circle cx="76" cy="66" r="3.400" fill="#2b2230"/><circle cx="77" cy="65" r="1" fill="#fff"/><circle cx="70" cy="76" r="4" fill="#ff9d9d" opacity=".7"/><path d="M80 80q6 2 9-2" stroke="#2b2230" stroke-width="2" fill="none"/><path d="M28 86v8M46 86v8M68 86v8" stroke="#f1cfa6" stroke-width="7" stroke-linecap="round"/><path d="M50 50q18-10 34 4l-3 6q-14-10-28-3z" fill="#d8262f"/>`,
heart1:heart('#ff4d78'),heart2:heart('#ff9ec0'),
cupid:`<path d="M30 62C4 58 4 34 14 30c10 6 18 14 22 24zM70 62c26-4 26-28 16-32-10 6-18 14-22 24z" fill="#fff"/><path d="M30 98c0-20 8-28 20-28s20 8 20 28z" fill="#ffd9bd"/><path d="M31 86h38v12H31z" fill="#ff8fb8"/><circle cx="50" cy="48" r="22" fill="#ffd9bd"/>${[[33,34],[42,27],[52,25],[62,29],[68,38]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="8" fill="#ffd166"/>`).join('')}<ellipse cx="50" cy="12" rx="15" ry="4" fill="none" stroke="#f5c451" stroke-width="3"/>${eyes(42,58,50)}${cheeks(35,65,57)}${smile(50,57,6)}`,
rose:`<path d="M50 50v48M50 78c-12 0-18-6-18-14 12 0 18 6 18 14zM50 86c10 0 16-6 16-12-10 0-16 5-16 12z" stroke="#2a8a48" stroke-width="4" fill="#2ba84a"/><circle cx="50" cy="32" r="25" fill="#e8264f"/><path d="M50 20c10 0 14 8 10 15s-18 6-18-2 10-9 12-3M30 30c2 16 14 22 28 18M66 18c-10-8-24-6-30 4" stroke="#8f1230" stroke-width="3.500" fill="none" stroke-linecap="round"/>`,
clover:`<path d="M50 52q2 26 16 42" stroke="#1f8f4a" stroke-width="6" fill="none" stroke-linecap="round"/>${[0,120,240].map(a=>`<path transform="rotate(${a} 50 48)" d="M50 48C24 34 28 10 42 12c5 1 8 5 8 9 0-4 3-8 8-9 14-2 18 22-8 36z" fill="#2fbf5b"/>`).join('')}`,
leprechaun:`<path d="M22 100c2-20 14-26 28-26s26 6 28 26z" fill="#1f8f4a"/><circle cx="50" cy="54" r="22" fill="#ffd9bd"/><path d="M28 52c-4 24 10 36 22 36s26-12 22-36c-4 12-10 14-22 14s-18-2-22-14z" fill="#f0761e"/><ellipse cx="50" cy="38" rx="36" ry="6" fill="#17733a"/><path d="M30 37l3-31h34l3 31z" fill="#1f8f4a"/><path d="M31 26h38l1 9H30z" fill="#2b2230"/><rect x="42" y="24" width="16" height="13" rx="2" fill="none" stroke="#f5c451" stroke-width="3.500"/>${eyes(42,58,52)}${cheeks(35,65,58)}${smile(50,70,6,'#7a2b00')}`,
coin:`<circle cx="50" cy="50" r="34" fill="#e0a21b"/><circle cx="50" cy="50" r="27" fill="#ffd94a"/><path d="M50 32l5 12 13 1-10 8 3 13-11-7-11 7 3-13-10-8 13-1z" fill="#e0a21b"/>`,
pancake:`<ellipse cx="50" cy="62" rx="42" ry="17" fill="#c97f34"/><ellipse cx="50" cy="55" rx="42" ry="17" fill="#f3c274"/><ellipse cx="50" cy="55" rx="33" ry="12" fill="#e9a94f"/><rect x="42" y="44" width="16" height="11" rx="2" fill="#fff3a8"/>`,
pan:`<path d="M66 70l30 22" stroke="#4a4050" stroke-width="9" stroke-linecap="round"/><ellipse cx="42" cy="62" rx="36" ry="20" fill="#5a5266"/><ellipse cx="42" cy="56" rx="36" ry="18" fill="#766d85"/><ellipse cx="42" cy="54" rx="28" ry="13" fill="#f3c274"/>${eyes(34,50,52)}${cheeks(26,58,57)}${smile(42,56,6)}`,
lemon:`<path d="M10 50c6-6 8-10 14-16 16-15 38-15 52 0 6 6 8 10 14 16-6 6-8 10-14 16-14 15-36 15-52 0-6-6-8-10-14-16z" fill="#ffe14a"/><ellipse cx="38" cy="38" rx="9" ry="5" fill="#fff" opacity=".6"/>`,
sun:`${[0,45,90,135,180,225,270,315].map(a=>`<path transform="rotate(${a} 50 50)" d="M43 20L50 2l7 18z" fill="#ffb01f"/>`).join('')}<circle cx="50" cy="50" r="28" fill="#ffd94a"/><path d="M27 44h20v5a9 8 0 0 1-18 0zM53 44h20l-2 5a9 8 0 0 1-18 0zM45 45h10" fill="#2b2230" stroke="#2b2230" stroke-width="2"/>${smile(50,60,9)}`,
icecream:`<path d="M34 50l16 48 16-48z" fill="#e0a560"/><path d="M40 52l16 26M60 52L44 78" stroke="#b97a3a" stroke-width="2.500"/><circle cx="50" cy="34" r="22" fill="#fff6e6"/><path d="M27 44q6 14 12 6 5 12 11 3 6 9 11-3 7 8 12-6z" fill="#fff6e6"/><rect x="60" y="0" width="9" height="30" rx="2" fill="#7a4a2a" transform="rotate(18 64 15)"/>${eyes(43,57,34)}${smile(50,41,5)}`,
gull:`<path d="M40 86v12M52 86v12" stroke="#ff9f1c" stroke-width="4" stroke-linecap="round"/><path d="M20 70c0-16 12-22 24-22 4-24 34-28 38-6 0 28-12 46-36 46-14 0-26-6-26-18z" fill="#fff"/><path d="M8 66c12-10 28-10 42 0-8 14-26 16-42 0z" fill="#aab6c8"/><path d="M80 34l18 5-17 6z" fill="#ff9f1c"/><circle cx="70" cy="34" r="3.500" fill="#2b2230"/><circle cx="71" cy="33" r="1" fill="#fff"/><path d="M84 48l10 8M88 46l8 8M82 44l12-8" stroke="#ffd94a" stroke-width="4" stroke-linecap="round"/>`,
balloon1:balloon('#ff5d73'),balloon2:balloon('#4cc9f0'),balloon3:balloon('#ffd166'),
cake:`<rect x="14" y="58" width="72" height="34" rx="6" fill="#ff9ec0"/><path d="M14 64q9 12 18 0 9 12 18 0 9 12 18 0 9 12 18 0v-4a6 6 0 0 0-6-6H20a6 6 0 0 0-6 6z" fill="#fff"/>${[30,50,70].map((x,i)=>`<rect x="${x-3}" y="34" width="6" height="22" fill="${['#4cc9f0','#ffd166','#7ae582'][i]}"/><path d="M${x} 18q7 9 0 14-7-5 0-14z" fill="#ff9f1c"/>`).join('')}${eyes(42,58,78)}${smile(50,83,5)}`,
bear:`<circle cx="28" cy="30" r="12" fill="#a56b3d"/><circle cx="72" cy="30" r="12" fill="#a56b3d"/><path d="M22 100c0-20 12-26 28-26s28 6 28 26z" fill="#a56b3d"/><circle cx="50" cy="50" r="28" fill="#b97a48"/><ellipse cx="50" cy="60" rx="13" ry="10" fill="#f1d3b0"/>${eyes(39,61,46,3.200)}<ellipse cx="50" cy="55" rx="4.500" ry="3.200" fill="#2b2230"/>${smile(50,61,5)}<path d="M36 26L50-2l14 28z" fill="#4cc9f0"/><path d="M42 14l14 6M39 21l20 5" stroke="#fff" stroke-width="3"/><circle cx="50" cy="1" r="5" fill="#ffd166"/>`,
fizz:`<path d="M34 6h32l-3 30c-1 12-6 18-13 18s-12-6-13-18z" fill="#dff3ff" opacity=".85"/><path d="M36 20h28l-2 16c-1 10-6 15-12 15s-11-5-12-15z" fill="#ffd94a"/><path d="M50 54v32M34 92q16-10 32 0z" stroke="#dff3ff" stroke-width="5" fill="#dff3ff" stroke-linecap="round"/>${eyes(44,56,32)}${smile(50,38,5)}`,
clock:`<circle cx="50" cy="54" r="38" fill="#f5c451"/><circle cx="50" cy="54" r="31" fill="#fff"/><path d="M26 20L12 32M74 20l14 12" stroke="#f5c451" stroke-width="9" stroke-linecap="round"/><path d="M50 54V30M50 54l-7-16" stroke="#2b2230" stroke-width="4" stroke-linecap="round"/>${eyes(39,61,58)}${smile(50,66,8)}`,
conf1:conf('#ff5d73'),conf2:conf('#4cc9f0'),conf3:conf('#ffd166'),conf4:conf('#7ae582')
};
const WIDE={sleigh:'0 0 200 80'};
const THEMES={
newyear:{greet:'Happy New Year!',accent:'#ffd166',gold:'#8ee3ff',bg:'#0b0d1c',glow:['#3a2f7a','#7a5a12'],fall:['conf1','conf2','conf3','conf4'],chars:['fizz','clock','bear'],line:['lights','#ffd166','#fff','#8ee3ff'],fireworks:1,
  ideas:['New Year countdown bangers','Songs for just after midnight','Best songs to sing arm in arm','Disco classics']},
valentines:{greet:"Happy Valentine's Day!",accent:'#ff7a9c',gold:'#ffc2d4',bg:'#1a0a14',glow:['#7a1238','#4a1050'],fall:['heart1','heart2'],up:1,chars:['cupid','bear','rose'],line:['bunting','#ff4d78','#ff9ec0','#fff'],
  ideas:['Best love songs ever','80s power ballads','Slow dance songs','Songs for the happily single']},
pancake:{greet:'Happy Pancake Day!',accent:'#ffc65c',gold:'#fff3a8',bg:'#17110a',glow:['#6b4210','#6b5a10'],fall:['pancake','lemon'],spin:1,chars:['pan','chick','bear'],line:['bunting','#ffc65c','#ffe14a','#fff'],
  ideas:['Feel-good breakfast songs','Songs about food','Songs to flip pancakes to']},
stpatricks:{greet:"Happy St Patrick's Day!",accent:'#3fd874',gold:'#ffd94a',bg:'#07140c',glow:['#0f5a2c','#5a4a0c'],fall:['clover','clover','coin'],spin:1,chars:['leprechaun','lamb','hedgehog'],line:['bunting','#2fbf5b','#fff','#ff9130'],
  ideas:['Irish pub singalongs','Best Irish bands','Songs for a good jig','90s Irish hits']},
easter:{greet:'Happy Easter!',accent:'#ff9ecb',gold:'#ffe066',bg:'#120f1e',glow:['#4a3a8a','#2f6a4a'],fall:['egg1','egg2','egg3','flower'],spin:1,chars:['bunny','chick','lamb'],hop:1,line:['bunting','#ff8fb8','#8fd3ff','#ffe066','#b8f2c0'],
  ideas:['Happy spring songs','Family singalongs','Songs about sunshine','Feel-good 60s hits']},
summer:{greet:'Happy bank holiday!',accent:'#ffc93c',gold:'#8fe3ff',bg:'#08131c',glow:['#0f5a7a','#7a4a10'],fall:['balloon1','balloon2','balloon3'],up:1,chars:['icecream','sun','gull'],line:['bunting','#e8323c','#fff','#3a6fd8'],
  ideas:['Summer barbecue songs','Beach party hits','Ibiza classics','Songs for a sunny afternoon']},
halloween:{greet:'Happy Halloween!',accent:'#ff9130',gold:'#c8f04a',bg:'#0e0916',glow:['#4a1f7a','#7a3408'],fall:['bat','candy','bat'],chars:['pumpkin','ghost','witchcat'],float:1,fly:'bat',line:['lights','#ff9130','#a56bff','#c8f04a'],
  ideas:['Halloween party classics','Spooky songs everyone knows','Songs from scary films','Songs about monsters']},
bonfire:{greet:'Remember, remember!',accent:'#ff8a3c',gold:'#ffd94a',bg:'#0a0b16',glow:['#7a2c08','#1c2a6a'],fall:['spark'],up:1,chars:['guy','hedgehog','rocket'],line:['lights','#ff8a3c','#ffd94a','#ff5d73'],fireworks:1,
  ideas:['Songs about fire','Songs to watch fireworks to','Big singalong anthems','Cosy autumn songs']},
christmas:{greet:'Merry Christmas!',accent:'#ff6b6b',gold:'#ffd166',bg:'#081410',glow:['#0f5a34','#6a1218'],fall:['flake','dot','flake','dot'],chars:['santa','elf','reindeer','snowman','tree'],fly:'sleigh',line:['lights','#ff4d4d','#3fd874','#ffd166','#5cc8ff'],
  ideas:['Christmas party classics','Wham at Christmas','Cheesy Christmas number ones','Cosy Christmas crooners','Christmas rock songs']},
birthday:{greet:'Happy Birthday!',accent:'#4cc9f0',gold:'#ffd166',bg:'#0f0d1c',glow:['#5a1f7a','#0f5a7a'],fall:['balloon1','balloon2','balloon3'],up:1,chars:['cake','bear','bunny'],line:['bunting','#ff5d73','#4cc9f0','#ffd166','#7ae582'],
  ideas:['Birthday party bangers','Songs everyone dances to','80s birthday disco','Kids party songs']}
};
const pic=(id,cls='')=>`<svg class="${cls}" viewBox="${WIDE[id]||'0 0 100 100'}" aria-hidden="true">${ART[id]}</svg>`;
const css=`
.tdeco{position:fixed;top:0;left:0;right:0;bottom:0;overflow:hidden;pointer-events:none;z-index:-1}.tv .tdeco{z-index:0}
.tdeco .glow{position:absolute;top:0;left:0;right:0;bottom:0;opacity:.55}.tv .tdeco .glow{opacity:.38}
.tp{position:absolute;will-change:transform;opacity:.5}.tv .tp{opacity:.75}
.tp svg{display:block;width:100%;height:100%}
.tp.down{top:-12vh;animation:tdown linear infinite}.tp.up{top:104vh;animation:tup linear infinite}
.tp svg.sw{animation:tsway 3.500s ease-in-out infinite alternate}.tp svg.sp{animation:tspin 9s linear infinite}
@keyframes tdown{to{transform:translate3d(var(--dx),120vh,0)}}@keyframes tup{to{transform:translate3d(var(--dx),-122vh,0)}}
@keyframes tsway{from{transform:translateX(-35%) rotate(-14deg)}to{transform:translateX(35%) rotate(14deg)}}@keyframes tspin{to{transform:rotate(360deg)}}
.tline{position:absolute;top:0;left:0;right:0;display:flex;justify-content:space-between;pointer-events:none;height:16px}.tv .tline{height:4.200vh;position:fixed;z-index:1}
.tline i{flex:1;position:relative;border-top:1.500px solid rgba(255,255,255,.3)}
.tline i::after{content:"";position:absolute;left:50%;top:-1px;background:var(--c)}
.tline.bunting i::after{width:74%;height:100%;transform:translateX(-50%);clip-path:polygon(0 0,100% 0,50% 100%);opacity:.9}
.tline.lights i::after{width:9px;height:13px;margin-left:-4px;border-radius:40% 40% 50% 50%;box-shadow:0 0 10px var(--c)}.tv .tline.lights i::after{width:1.700vh;height:2.500vh;margin-left:-.8vh;box-shadow:0 0 2vh var(--c)}
.tmove .tline.lights i::after{animation:tblink 1.800s ease-in-out infinite alternate}.tmove .tline.lights i:nth-child(2n)::after{animation-delay:.9s}.tmove .tline.lights i:nth-child(3n)::after{animation-delay:.4s}
@keyframes tblink{from{opacity:1}to{opacity:.35}}
.tchar{display:inline-block;overflow:visible;cursor:pointer}.tmove .tchar{animation:tbob 2.400s ease-in-out infinite}
@keyframes tbob{0%,100%{transform:translateY(0) rotate(-3deg)}50%{transform:translateY(-7%) rotate(3deg)}}
.tlogo{width:46px;height:46px;vertical-align:-12px;margin-right:4px}
.tfoot{text-align:center;margin-top:34px}.tfoot .tchar{width:58px;height:58px;margin:0 5px}.tfoot .tchar:nth-child(2){animation-delay:-.8s}.tfoot .tchar:nth-child(3){animation-delay:-1.600s}.tfoot p{margin:8px 0 0;font-weight:800;color:var(--gold);font-size:1.050rem;overflow-wrap:anywhere}
.tgreet{font-size:3.800vh;font-weight:900;color:var(--gold);line-height:1.150;display:flex;align-items:center;gap:1.500vh;overflow-wrap:anywhere}.tgreet .tchar{width:10vh;height:10vh;flex:none}
.tpeek{position:absolute;bottom:-1.500vh;width:15vh;height:15vh}
.twalk{position:absolute;bottom:0;left:-22vh;width:17vh;height:17vh;animation:twalk 15s linear forwards}.twalk svg{width:100%;height:100%;animation:tstep .5s ease-in-out infinite alternate}
.twalk.hop svg{animation:thop .55s cubic-bezier(.3,0,.6,1) infinite alternate}.twalk.float{bottom:7vh}.twalk.float svg{animation:thop 1.600s ease-in-out infinite alternate}
@keyframes twalk{to{transform:translate3d(calc(100vw + 44vh),0,0)}}@keyframes tstep{from{transform:rotate(-7deg)}to{transform:rotate(7deg) translateY(-4%)}}@keyframes thop{to{transform:translateY(-32%)}}
.tfly{position:absolute;top:9vh;left:-46vh;width:40vh;height:16vh;animation:tfly 13s linear forwards}.tfly svg{width:100%;height:100%}
@keyframes tfly{0%{transform:translate3d(0,8vh,0) rotate(-4deg)}50%{transform:translate3d(calc(50vw + 45vh),-3vh,0)}100%{transform:translate3d(calc(100vw + 92vh),5vh,0) rotate(4deg)}}
.tb{position:fixed;width:26px;height:26px;margin:-13px;pointer-events:none;z-index:70;animation:tb 1.100s cubic-bezier(.1,.7,.4,1) forwards}.tb svg{width:100%;height:100%}
@keyframes tb{0%{transform:scale(.2);opacity:1}70%{opacity:1}100%{transform:translate3d(var(--x),var(--y),0) rotate(var(--r)) scale(1.100);opacity:0}}
.tfw{position:absolute;width:0;height:0}.tfw i{position:absolute;width:.8vh;height:.8vh;min-width:4px;min-height:4px;border-radius:50%;background:var(--c);animation:tfw 1.500s cubic-bezier(.1,.6,.4,1) forwards}
@keyframes tfw{0%{transform:none;opacity:1}100%{transform:translate3d(var(--x),var(--y),0) scale(.3);opacity:0}}
body.themed{background:transparent}body.themed .searchbar{background:none}`;
let cur=null,layer=null,timers=[],motion=true;
const TV=()=>document.body.classList.contains('tv');
const pick=a=>a[Math.floor(Math.random()*a.length)],rnd=(a,b)=>a+Math.random()*(b-a);
const calm=()=>!cur||!cur.motion||matchMedia('(prefers-reduced-motion: reduce)').matches;
function clear(){timers.forEach(clearInterval);timers=[];document.querySelectorAll('.tdeco,.tline,.tfoot,.tgreet,.tb').forEach(e=>e.remove());
  const l=document.querySelector('#logo');if(l)l.innerHTML='🎵';
  ['--accent','--accent2','--gold','--bg'].forEach(v=>document.documentElement.style.removeProperty(v));document.body.classList.remove('themed','tmove')}
function el(tag,cls,html){const e=document.createElement(tag);e.className=cls;e.innerHTML=html||'';return e}
function passBy(id){if(!layer||calm()||document.hidden)return;const t=THEMES[cur.name];
  const e=el('div','twalk'+(t.hop&&id==='bunny'?' hop':'')+(t.float?' float':''),pic(id));layer.appendChild(e);setTimeout(()=>e.remove(),15500)}
function flyBy(){const t=THEMES[cur&&cur.name];if(!layer||calm()||document.hidden||!t.fly)return;
  const e=el('div','tfly',pic(t.fly));layer.appendChild(e);setTimeout(()=>e.remove(),13500)}
function firework(force){if(!layer||(force!==true&&calm())||document.hidden)return;const e=el('div','tfw'),c=pick(['#ff5d73','#ffd166','#5cc8ff','#7ae582','#c77dff','#fff']),r=TV()?16:22;
  e.style.left=rnd(8,92)+'%';e.style.top=rnd(8,50)+'%';e.style.setProperty('--c',c);
  for(let i=0;i<18;i++){const d=document.createElement('i'),a=i*Math.PI/9,k=r*(i%2?1:.6);d.style.setProperty('--x',Math.cos(a)*k+'vh');d.style.setProperty('--y',Math.sin(a)*k*.9+'vh');e.appendChild(d)}
  layer.appendChild(e);setTimeout(()=>e.remove(),1600)}
/* a little shower of eggs, snowflakes or whatever suits, from the middle of an element */
function burst(from){if(!cur||calm())return;const t=THEMES[cur.name],b=from.getBoundingClientRect();
  for(let i=0;i<14;i++){const e=el('div','tb',pic(pick(t.fall.concat(t.chars[0])))),a=Math.random()*6.283,k=rnd(60,150);
    e.style.left=b.left+b.width/2+'px';e.style.top=b.top+b.height/2+'px';e.style.setProperty('--x',Math.cos(a)*k+'px');e.style.setProperty('--y',Math.sin(a)*k-30+'px');e.style.setProperty('--r',rnd(-300,300)+'deg');
    document.body.appendChild(e);setTimeout(()=>e.remove(),1150)}}
function apply(th){
  const forced=new URLSearchParams(location.search).get('preview');
  if(forced!==null)th={name:forced,motion:true,message:(th&&th.message)||''};
  motion=!th||th.motion!==false;
  const name=th&&THEMES[th.name]?th.name:'';
  const next=name?{name,motion:!!th.motion,message:th.message||''}:null;
  if(JSON.stringify(next)===JSON.stringify(cur))return;
  clear();cur=next;layer=null;window.dispatchEvent(new Event('themechange'));if(!cur)return;
  if(!document.querySelector('#themecss')){const s=document.createElement('style');s.id='themecss';s.textContent=css;document.head.appendChild(s)}
  const t=THEMES[name],tv=TV(),root=document.documentElement.style,move=!calm();
  root.setProperty('--accent',t.accent);root.setProperty('--accent2',t.accent);root.setProperty('--gold',t.gold);root.setProperty('--bg',t.bg);
  document.body.classList.add('themed');document.body.classList.toggle('tmove',move);
  layer=el('div','tdeco');const g=el('div','glow');
  g.style.background=`radial-gradient(ellipse at 15% 0%,${t.glow[0]},transparent 60%),radial-gradient(ellipse at 90% 100%,${t.glow[1]},transparent 60%)`;layer.appendChild(g);
  const n=tv?22:11;
  for(let i=0;i<n;i++){const id=t.fall[i%t.fall.length],small=id==='dot',size=(small?rnd(.8,1.6):rnd(2.6,5))*(tv?1:.85),d=rnd(13,26);
    const p=el('div','tp '+(t.up?'up':'down'),pic(id,t.spin&&i%2?'sp':'sw'));
    p.style.cssText=`left:${(i+Math.random())*100/n}%;width:${size}vh;height:${size}vh;--dx:${rnd(-8,8)}vw;animation-duration:${d}s;animation-delay:${-rnd(0,d)}s`;
    if(!move){p.style.animation='none';p.style.top=rnd(4,92)+'vh'}
    layer.appendChild(p)}
  const stage=tv&&document.querySelector('.stage');if(stage)stage.before(layer);else document.body.prepend(layer); // on the TV: in front of the blurred cover art, behind the words
  const [kind,...cols]=t.line,line=el('div','tline '+kind);
  for(let i=0,m=tv?34:18;i<m;i++){const b=document.createElement('i');b.style.setProperty('--c',cols[i%cols.length]);line.appendChild(b)}
  document.body.prepend(line);
  const words=cur.message||t.greet;
  if(tv){
    const side=document.querySelector('.side');
    if(side){const gr=el('div','tgreet',pic(t.chars[0],'tchar')+'<span></span>');gr.querySelector('span').textContent=words;side.prepend(gr)}
    const k=el('div','tpeek',pic(t.chars[1],'tchar'));k.style.left='46vw';layer.appendChild(k);
    if(move){let i=0;const walk=()=>passBy(t.chars[i++%t.chars.length]);setTimeout(()=>{if(cur&&cur.name===name)t.fly?flyBy():walk()},4000);
      timers.push(setInterval(walk,38000));if(t.fly)timers.push(setInterval(flyBy,75000));if(t.fireworks)timers.push(setInterval(firework,2600))}
  }else{
    const l=document.querySelector('#logo');if(l)l.innerHTML=pic(t.chars[0],'tchar tlogo');
    const w=document.querySelector('.wrap');
    if(w){const ft=el('div','tfoot',t.chars.slice(0,3).map(c=>pic(c,'tchar')).join('')+'<p></p>');ft.querySelector('p').textContent=words;w.appendChild(ft)}
    if(move&&t.fireworks)timers.push(setInterval(firework,4200));
  }}
document.addEventListener('click',e=>{const c=e.target.closest&&e.target.closest('.tchar');if(c)burst(c)});
/* fireworks for `secs` seconds, whatever the theme */
function celebrate(secs){if(!layer){layer=el('div','tdeco');layer.style.zIndex=7;document.body.appendChild(layer);
    if(!document.querySelector('#themecss')){const s=document.createElement('style');s.id='themecss';s.textContent=css;document.head.appendChild(s)}}
  const show=layer,up=()=>{const keep=layer;layer=layer||show;firework(true);layer=keep};up();const t=setInterval(up,450);setTimeout(()=>clearInterval(t),secs*1000)}
window.Theme={moving:()=>!matchMedia('(prefers-reduced-motion: reduce)').matches&&motion,greet:()=>cur?THEMES[cur.name].greet:null,celebrate,apply,burst,passBy:()=>{if(cur)passBy(pick(THEMES[cur.name].chars))},ideas:()=>cur?THEMES[cur.name].ideas:null,pic,all:THEMES};
})();

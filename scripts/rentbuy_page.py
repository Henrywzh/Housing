"""web/data/rentbuy.html: 买 vs 租, drawn from rentbuy.json (build_rentbuy.py) and the engine in rentbuy_engine.js."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import radar_page

ROOT = pathlib.Path(__file__).resolve().parents[1]
HEAD = radar_page.PAGE[:radar_page.PAGE.index("</style>")].replace("<title>市场雷达</title>", "<title>买 vs 租</title>")
EXTRA_CSS = r'''
.fm{display:grid;grid-template-columns:repeat(auto-fill,minmax(188px,1fr));gap:8px 12px;margin-top:6px}
.fm label{display:flex;flex-direction:column;gap:2px;font-size:12px;color:var(--muted)}
.fm input,.fm select{font:inherit;padding:5px 7px;border:1px solid var(--rule);border-radius:6px;background:var(--panel-2);color:var(--ink);width:100%}
.fm .u{font-size:11px;color:var(--muted)}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:6px 0}
.chip{padding:3px 10px;border:1px solid var(--rule);border-radius:14px;background:var(--panel-2);color:var(--ink-2);font-size:12px;cursor:pointer}
.chip:hover{border-color:var(--blue)}
.heat td{text-align:center;font-family:"IBM Plex Mono",monospace;font-size:11.5px;padding:6px 4px}
.verdict{font-size:15px;line-height:1.6}
.good{color:var(--pos)} .bad{color:var(--neg)}
.src{font-size:11.5px;color:var(--muted)}
details{margin:6px 0} summary{cursor:pointer;color:var(--ink-2);font-size:13px}
'''
BODY = r'''</style></head><body><div class="wrap">

<div class="card">
<h1>买 vs 租 <span class="pill" id="asof">—</span></h1>
<p class="sub"><b>默认值是按你的情况填的：</b>夫妻两人住（太太是学生），一居室或 studio，预算 £250–390k（最好 £300k 以下），首付 £200–250k，首次置业，香港没有住宅，年收入 £115k。下面第 1 节列出这个预算里伦敦哪些片区有一居室成交、新签约租金大约是多少，点「用这个」就会带入。把买房和租房放在<b>同一套假设</b>下比：两边每个月多花、少花的钱，都按你的资金回报率滚存起来，到期末比谁的净资产更高。所有假设都能改，来源和不确定的地方写在最底下。<b>这不是投资建议</b>，印花税、按揭资格和出租税务请以律师和持牌顾问为准。</p>
<div class="warn"><b>最影响结论的是三个数：</b>你看中的那类公寓的真实挂牌月租、你的现金放着能赚多少（首付很大，所以这个数很关键），以及你打算住几年。ONS 的租金指数是整个出租存量的平均，<b>比新签约租金低</b>：Rightmove 2026 年 Q2 伦敦新挂牌平均 £2,791，ONS 同期存量平均 £2,332，差约 20%。默认在 ONS 一居室租金上加 20%（就是这个差距），并按价格缩放；<b>请换成你实际看到的挂牌价</b>：下面每张表的「月租」一列都可以直接改，结果马上重算。</div>
</div>

<div class="card" id="bld">
<h2>找楼盘 · 已建成、2016 年后首次售出、已经有二手成交的开发项目</h2>
<p class="sub">先选<b>开发项目</b>，再看房源。一个项目是相邻（180 米内）、首批新房成交相差不到 3 年的楼栋合起来：Price Paid 里一个邮编只是一栋楼，Embassy Gardens 就有 35 个邮编。每个项目写了它<b>自己的二手成交</b>：近 12 / 24 个月转手几套、卖多少钱、比当年新房价高还是低、同一套房转手赚了还是亏了；再配上开发商、楼层（OpenStreetMap）和 HomeViews 住户评分。<b>楼龄</b>用项目第一笔新房成交的日期算：Price Paid 在法律完成时登记，所以接近竣工时间。地图上的「二手楼盘」图层是同一份数据。</p>
<div class="fm" id="bf">
 <label>项目规模（2016 起首次售出的新房套数）≥<input id="bf_u" type="number" value="100" min="0" step="25"></label>
 <label>楼层（中位）≥<input id="bf_lv" type="number" value="0" min="0" step="1"></label>
 <label>近 3 年有几笔 £250–390k 的转手 ≥<input id="bf_bud" type="number" value="2" min="0" step="1"></label>
 <label>近 24 个月转手 ≥（好不好卖）<input id="bf_liq" type="number" value="4" min="0" step="1"></label>
 <label>到 Green Park ≤（分钟）<input id="bf_gp" type="number" value="60" step="5"></label>
 <label>开发商类型<select id="bf_kind"><option value="all">全部</option><option value="noha">排除住房协会、租赁型房东主导的项目</option></select></label>
 <label>搜索项目 / 区 / 站 / 开发商<input id="bf_q" type="text" placeholder="如 Royal Wharf、Harrow、Berkeley"></label>
 <label>排序<select id="bf_sort"><option value="n24">近 24 月转手多→少</option><option value="ref">低端价低→高</option><option value="gp">通勤短→长</option><option value="ann">同户转手年化 高→低</option><option value="loss">亏本转手比例 低→高</option><option value="rate">住户评分 高→低</option><option value="diff">5 年买比租 多→少</option></select></label>
</div>
<p class="note" id="bf_sum"></p>
<div class="scroll"><table id="bt"></table></div>
<p class="note"><span class="chip" id="bf_more" style="display:none">显示更多</span></p>
<p class="note" id="bt_n"></p>
</div>

<div class="card" id="find">
<h2>1 · 找房：你点名的片区，和其他选择</h2>
<p class="sub">三张表：在售的新楼盘（开发商官网）、二手的新公寓（楼龄 13 年内，按地铁站）、老房区（Raynes Park、Streatham、Harrow 等）。最后几列用<b>你下面填的假设</b>现算「住 N 年后，买比租多多少」，改假设表会跟着变。点「用这个」把价格和租金带到下面的计算。月租 = ONS 该区一居室存量租金 × (1 + 新租约上浮)，是<b>区级估算，不是这栋楼的挂牌价</b>。</p>
<div class="chips" id="findsort"><span class="note" style="margin:0 6px 0 0">表 2、3 排序：</span><span class="chip" data-s="p25">价格低→高</span><span class="chip" data-s="gp">通勤短→长</span><span class="chip" data-s="diff">买比租多→少</span></div>
<h3>1a · 在售的新楼盘</h3>
<div class="scroll"><table id="dv"></table></div>
<p class="note" id="dv_n"></p>
<h3>1b · 二手的新公寓：楼龄 13 年内的楼，近两年成交，按最近的地铁站</h3>
<div class="scroll"><table id="ar"></table></div>
<p class="note" id="ar_n"></p>
<h3>1c · 老房区：你点名的 Raynes Park、Streatham、Harrow、Hendon、Kidbrooke 周边</h3>
<div class="scroll"><table id="od"></table></div>
<p class="note" id="od_n"></p>
<details><summary>一居室大小（33–58 平方米）的精确成交价：配 EPC 面积，只有已有新建大盘的片区</summary>
<div class="scroll"><table id="mk"></table></div><p class="note" id="mk_n"></p></details>
</div>

<div class="card">
<h2>2 · 你的情况</h2>
<div class="fm">
 <label>区（给默认租金）<select id="bor"></select></label>
 <label>价格 £<input type="number" id="P" value="330000" step="10000" min="100000"></label>
 <label>新房还是二手<select id="type"><option value="resale">二手（resale）</option><option value="new">新房（新建，首次出售）</option></select></label>
 <label>面积 平方英尺<input type="number" id="size" value="550" step="10" min="200"><span class="u">一居室约 450–570，studio 约 350–400</span></label>
 <label>同类公寓的月租 £（请填真实挂牌价）<input type="number" id="rent0" value="1800" step="50" min="500"><span class="u" id="yieldnote"></span></label>
 <label>首付（现金）£<input type="number" id="depG" value="200000" step="10000" min="10000"><span class="u" id="ltvnote"></span></label>
 <label>新签约租金比 ONS 存量高 %<input type="number" id="uplift" value="20" step="1"><span class="u">Rightmove 新挂牌 vs ONS 存量，伦敦整体 +20%</span></label>
 <label>你的年收入 £<input type="number" id="income" value="115000" step="5000"><span class="u">用于按揭倍数和税</span></label>
 <label>先住几年<input type="number" id="N" value="5" min="1" max="20"></label>
 <label>之后<select id="after"><option value="sell">卖掉</option><option value="let">出租（你回香港）</option></select></label>
 <label id="Hwrap">出租到第几年<input type="number" id="H" value="16" min="6" max="30"><span class="u">孩子 2043 年上中学 ≈ 第 16 年</span></label>
</div>
<div class="chips" id="scen"></div>
<div class="fm">
 <label>房价年增长 %（该房型）<input type="number" id="gh" value="0" step="0.5"></label>
 <label>租金年增长 %<input type="number" id="gr" value="3" step="0.5"></label>
 <label>你的资金回报率 %（税后）<input type="number" id="rf" value="3.5" step="0.1"><span class="u" id="rfnote">首付不买房会放在哪里</span></label>
 <label>按揭固定期<select id="fix"><option value="5">5 年固定</option><option value="2">2 年固定</option></select></label>
 <label>按揭利率 %<input type="number" id="rFix" step="0.01"><span class="u" id="ratenote"></span></label>
 <label>固定期后利率 %<input type="number" id="rAfter" step="0.01"></label>
 <label>按揭年限<input type="number" id="term" value="30" min="10" max="40"></label>
</div>
<details><summary>成本和税的假设（点开改）</summary>
<div class="fm">
 <label>名下是否有其他住宅<select id="own"><option value="ftb">没有（首次置业，符合减免）</option><option value="none">没有，但不符合减免</option><option value="addl">有（如香港自住房）：+5%</option></select></label>
 <label>买入时不是英国税务居民<select id="nonres"><option value="0">否</option><option value="1">是：印花税再 +2%</option></select></label>
 <label>服务费 £/平方英尺/年<input type="number" id="scp" step="0.1"></label>
 <label>服务费每年上涨 %<input type="number" id="scg" value="5" step="0.5"></label>
 <label>地租 £/年<input type="number" id="ground" step="50"></label>
 <label>维修 占房价 %/年<input type="number" id="maint" step="0.05"></label>
 <label>买入律师费 £<input type="number" id="legal" value="2500" step="100"></label>
 <label>验房 £<input type="number" id="survey" value="600" step="50"></label>
 <label>按揭手续费 £<input type="number" id="fee" value="1500" step="100"></label>
 <label>卖出中介费 % (含增值税)<input type="number" id="agent" value="1.5" step="0.1"></label>
 <label>卖出律师及其他 £<input type="number" id="sellLegal" value="1900" step="100"></label>
 <label>提前还款违约金 %/剩余年<input type="number" id="erc" value="1" step="0.5"></label>
 <label>租房每几年搬一次<input type="number" id="moveEvery" value="3" step="1" min="0"></label>
 <label>每次搬家 £<input type="number" id="moveCost" value="800" step="100"></label>
 <label>开发商补贴 £（仅新房）<input type="number" id="incentive" value="0" step="1000"></label>
 <label>新房转手折价系数<input type="number" id="nbMult" value="1" step="0.25" min="0"><span class="u">1 = 照实测；0 = 不折价</span></label>
 <label>出租期间按揭利率 %<input type="number" id="rLet" value="5.55" step="0.05"><span class="u">买房出租按揭 2 年固定 5.55%（Rightmove 2026-Q2）</span></label>
 <label>出租：管理费 %<input type="number" id="mgmt" value="15" step="1"></label>
 <label>出租：空置 %<input type="number" id="void" value="4" step="1"></label>
 <label>出租：租金所得税 %<input type="number" id="tInc" value="22" step="1"><span class="u">2027/28 起基本税率 22%</span></label>
 <label>出租后再卖：资本利得税 %<input type="number" id="cgt" value="24" step="1"></label>
</div></details>
</div>

<div class="card">
<h2>3 · 结果</h2>
<div class="grid" id="tiles"></div>
<p class="verdict" id="verdict" style="margin-top:12px"></p>
<h3>现在这组假设下，钱花在哪里（名义英镑，持有期合计）</h3>
<div class="scroll"><table id="decomp"></table></div>
<p class="note" id="decomp_n"></p>
</div>

<div class="card" id="scn_card">
<h2>3b · 住 3 / 5 / 7 年，以及住完出租：房价跌、不动、涨</h2>
<p class="sub">用上面「你的情况」里填的那一套房子和假设，只改<b>住的年数</b>和<b>房价年增长</b>。数字 = 买比租多出的钱（正 = 买更划算），租金增长用你填的那个值。</p>
<h3 style="margin-top:6px">A · 住满 N 年就卖掉</h3>
<div class="scroll"><table class="heat" id="scnA"></table></div>
<h3>B · 住 N 年后回香港，把房子出租，持有到第 <span id="scnHy">16</span> 年再卖</h3>
<div class="scroll"><table class="heat" id="scnB"></table></div>
<p class="note" id="scn_n"></p>
</div>

<div class="card">
<h2>4 · 住几年才划算？</h2>
<p class="sub">每个点 = 「住这么多年就卖掉」买比租多出的净资产。线越过 0 的那一年就是盈亏平衡。三条线是房价增长比你的假设低 2 个点、等于你的假设、高 2 个点。</p>
<canvas id="hz" height="260"></canvas>
<p class="note" id="hz_n"></p>
</div>

<div class="card">
<h2>5 · 哪些假设最重要</h2>
<div class="cols">
 <div><h3 style="margin-top:0">每个假设单独变动时，结果变多少</h3><canvas id="tor" height="270"></canvas><p class="note" id="tor_n"></p></div>
 <div><h3 style="margin-top:0">房价增长 × 租金增长（买比租多出的 £ 千）</h3><div class="scroll"><table class="heat" id="heat"></table></div><p class="note" id="heat_n"></p></div>
</div>
</div>

<div class="card">
<h2>6 · 伦敦公寓过去真的怎么走的</h2>
<p class="sub">不用任何增长假设：把「过去每一个月买入、住 N 年后卖出」的真实伦敦公寓价格走势，套到你的房价、首付和成本上。租金在 2005 年以后用真实的租金指数，之前用你的租金增长假设。<b>按揭利率和成本仍是你现在填的，所以这是「用历史价格走势回放」，不是「当时买会怎样」。</b></p>
<div class="grid" id="win_tiles"></div>
<canvas id="win" height="230" style="margin-top:10px"></canvas>
<p class="note" id="win_n"></p>
</div>

<div class="card" id="nbcard">
<h2>7 · 新房 vs 二手</h2>
<p class="sub">新房和二手差在四件事：首次转手时的折价、服务费、地租、开发商的补贴。填你看到的两套房（默认同价、同租金），算两者各自相对于租房的结果，以及<b>新房的租金要比二手高多少，才和二手一样划算</b>（新房楼龄新、能效好，租金可能略高）。</p>
<div class="fm">
 <label>新房价格 £<input type="number" id="Pn" step="10000"></label>
 <label>二手价格 £<input type="number" id="Pr" step="10000"></label>
 <label>新房服务费 £/平方英尺<input type="number" id="scn" value="5.5" step="0.1"></label>
 <label>二手服务费 £/平方英尺<input type="number" id="scr" value="4" step="0.1"></label>
 <label>新房地租 £/年<input type="number" id="grn" value="0" step="50"></label>
 <label>二手地租 £/年<input type="number" id="grr" value="250" step="50"></label>
 <label>新房补贴 £<input type="number" id="inn" value="0" step="1000"></label>
</div>
<div class="grid" id="nb_tiles" style="margin-top:10px"></div>
<h3>实测：新房首次转手比二手少涨多少</h3>
<p class="sub">用 Price Paid 里「同一套公寓的前后两次成交」配对：一组第一次是新房，一组本来就是二手；都和该区同期的公寓均价比，两组的中位数之差就是新房多放弃的部分。</p>
<div class="scroll"><table id="nbt"></table></div>
<p class="note" id="nbt_n"></p>
</div>

<div class="card">
<h2>8 · 假设和来源</h2>
<div class="scroll"><table id="assume"></table></div>
<h3>模型没算、但会影响决定的事</h3>
<div id="beyond"></div>
<p class="note" id="srcs"></p>
</div>
</div>
<script>
/*ENGINE*/
const $ = id => document.getElementById(id);
const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : v.toLocaleString('en-GB', {minimumFractionDigits: d, maximumFractionDigits: d});
const sg = (v, d = 1) => { if (v == null || !isFinite(v)) return '—'; const t = Math.abs(v).toFixed(d); return (+t === 0 ? '' : v > 0 ? '+' : '−') + t; };
const gbp = v => v == null ? '—' : (v < 0 ? '−£' : '£') + Math.round(Math.abs(v)).toLocaleString('en-GB');
const gk = v => v == null ? '—' : (v < 0 ? '−£' : '+£') + fmt(Math.abs(v) / 1000, 0) + 'k';
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
let D = null;

function canvas(id){ const c = $(id), dpr = devicePixelRatio || 1, w = c.clientWidth, h = +c.getAttribute('height');
  c.width = w * dpr; c.height = h * dpr; c.style.height = h + 'px'; const g = c.getContext('2d'); g.scale(dpr, dpr); g.font = '11px "IBM Plex Mono",monospace'; return {g, w, h}; }
function axes(g, w, h, m, x0, x1, y0, y1, xf, yf, nx = 4, ny = 4){
  g.strokeStyle = css('--rule'); g.fillStyle = css('--muted'); g.lineWidth = 1;
  for (let i = 0; i <= ny; i++){ const v = y0 + (y1 - y0) * i / ny, y = h - m.b - (v - y0) / (y1 - y0) * (h - m.t - m.b);
    g.beginPath(); g.moveTo(m.l, y); g.lineTo(w - m.r, y); g.stroke(); g.textAlign = 'right'; g.fillText(yf(v), m.l - 5, y + 4); }
  for (let i = 0; i <= nx; i++){ const v = x0 + (x1 - x0) * i / nx, x = m.l + (v - x0) / (x1 - x0) * (w - m.l - m.r);
    g.textAlign = 'center'; g.fillText(xf(v), x, h - m.b + 14); }
}

// ------------------------------------------------------------------ inputs
function typeDefaults(t){            // service charge, ground rent, repairs: what a typical flat of each kind carries
  return t === 'new' ? {scp: 5.5, ground: 0, maint: 0.15} : {scp: 4.5, ground: 250, maint: 0.30};
}
function ltvRate(){                   // BoE average new fixed rate at 75% LTV, nudged toward the 90% rate for a smaller deposit
  const R = D.rates, dep = depPct(), fixed = +$('fix').value;
  const base = fixed === 5 ? R.mort5y75 : R.mort2y75, spread = R.mort2y90 - R.mort2y75;
  return base + Math.max(0, Math.min(1, (25 - dep) / 15)) * spread;
}
const depPct = () => Math.max(0, Math.min(100, +$('depG').value / Math.max(+$('P').value, 1) * 100));
function read(over){
  const t = $('type').value, own = $('own').value, N = +$('N').value, let_ = $('after').value === 'let';
  const x = {P: +$('P').value, dep: depPct(), type: t, rent0: +$('rent0').value, N, H: let_ ? Math.max(+$('H').value, N) : N, gh: +$('gh').value, gr: +$('gr').value, rf: +$('rf').value,
    rFix: +$('rFix').value, rAfter: +$('rAfter').value, fix: +$('fix').value, term: +$('term').value, fee: +$('fee').value, erc: +$('erc').value,
    sc0: +$('scp').value * +$('size').value, scg: +$('scg').value, groundRent: +$('ground').value, maint: +$('maint').value,
    legal: +$('legal').value, survey: +$('survey').value, broker: 0, agent: +$('agent').value, sellLegal: +$('sellLegal').value,
    moveCost: +$('moveCost').value, moveEvery: +$('moveEvery').value, ftb: own === 'ftb', addl: own === 'addl', nonres: $('nonres').value === '1',
    incentive: t === 'new' ? +$('incentive').value : 0, nbMult: +$('nbMult').value, nb: D.newbuild.rows, rLet: +$('rLet').value || null, mgmt: +$('mgmt').value, void: +$('void').value, tInc: +$('tInc').value, cgt: +$('cgt').value};
  return over ? {...x, ...over} : x;
}
function cagr(arr, months){ return arr.length > months ? (Math.pow(arr[arr.length - 1] / arr[arr.length - 1 - months], 12 / months) - 1) * 100 : null; }

// ------------------------------------------------------------------ the page
function draw(){
  const x = read(), r = simulate(x), H = x.H, pv = r.diff / Math.pow(1 + x.rf / 100, H);
  const fl = D.london.flat, rn = D.london.rent;
  // tiles
  const be = solveGh(x), br = solveRent(x);
  const flatC = [cagr(fl, 60), cagr(fl, 120), cagr(fl, 240), cagr(fl, 360)];
  const W = windows({...x, H: x.N}, fl, D.london.flat_from, rn, D.london.rent_from), share = W.filter(w => w.diff > 0).length / W.length;
  const Wr = W.filter(w => w.realRent), shareR = Wr.length ? Wr.filter(w => w.diff > 0).length / Wr.length : null;
  const Wp = W.filter(w => w.start >= '2008-01'), shareP = Wp.length ? Wp.filter(w => w.diff > 0).length / Wp.length : null;
  const yld = x.rent0 * 12 / x.P * 100;
  $('yieldnote').textContent = `毛收益率 ${fmt(yld, 1)}%（月租×12÷房价）`;
  const loan = x.P * (1 - x.dep / 100), inc = +$('income').value;
  $('ltvnote').textContent = `贷款 ${gbp(loan)}（LTV ${fmt(100 - x.dep, 0)}%${inc ? '，约 ' + fmt(loan / inc, 1) + ' 倍收入' : ''}）；买入费用另需现金`;
  const gl = D.rates.gilt5y, aft = (t) => fmt(gl * (1 - t), 1);
  $('rfnote').textContent = `5 年国债 ${fmt(gl, 2)}%：交 40% 税后 ${aft(.4)}%，在 £100–125k 的 60% 档 ${aft(.6)}%；ISA、低票息国债更高`;
  $('tiles').innerHTML = `
   <div class="tile"><div class="l">${H} 年后：买 比 租</div><div class="v ${r.diff >= 0 ? 'good' : 'bad'}">${gk(r.diff)}</div><div class="d">折现到今天 ${gk(pv)}（按你的 ${fmt(x.rf, 1)}% 回报率）</div></div>
   <div class="tile"><div class="l">盈亏平衡：房价年增长</div><div class="v">${be == null ? '—' : sg(be, 1) + '%'}</div><div class="d">低于它，租更划算。你的假设 ${sg(x.gh, 1)}%；伦敦公寓过去 10 年年均 ${sg(flatC[1], 1)}%，20 年 ${sg(flatC[2], 1)}%</div></div>
   <div class="tile"><div class="l">盈亏平衡：同类公寓月租</div><div class="v">${br == null ? '—' : gbp(br)}</div><div class="d">能租到比它便宜的同类房子，租更划算。你填的是 ${gbp(x.rent0)}${br ? '（' + (x.rent0 >= br ? '高于' : '低于') + '盈亏线 ' + fmt(Math.abs(x.rent0 / br - 1) * 100, 0) + '%）' : ''}</div></div>
   <div class="tile"><div class="l">历史回放：${x.N} 年窗口里买更划算的比例</div><div class="v">${fmt(share * 100, 0)}%</div><div class="d">${W.length} 个起点（1995 起）${shareR != null ? '；2005 年起（用真实租金）' + fmt(shareR * 100, 0) + '%' : ''}${shareP != null ? '；<b>2008 年起 ' + fmt(shareP * 100, 0) + '%</b>' : ''}。窗口高度重叠，独立样本约 ${Math.max(1, Math.round(W.length / (x.N * 12)))} 个</div></div>`;
  const mpay = r.pay1;
  const mDiff = {rent: x.rent0, buy: mpay + x.sc0 / 12 + x.groundRent / 12 + x.maint / 100 * x.P / 12};
  $('verdict').innerHTML = `<b>读法：</b>第一年你每月租金 ${gbp(x.rent0)}，买的话每月花 ${gbp(mDiff.buy)}（月供 ${gbp(mpay)} + 服务费、地租、维修 ${gbp(mDiff.buy - mpay)}）。${x.type === 'new' ? '' : ''}`
    + `印花税及买入费用 ${gbp(r.buyCosts)}（其中印花税 ${gbp(r.sdlt)}），首付 ${gbp(x.P * x.dep / 100)}，合计要先拿出 ${gbp(x.P * x.dep / 100 + r.buyCosts)}。`
    + (H === x.N ? `住满 ${x.N} 年卖掉：房价 ${gbp(r.Vexit)}（${x.type === 'new' ? '已扣新房首次转手折价 ' + sg(nbGap(x.nb, H) * x.nbMult, 1) + '%；' : ''}卖房费用 ${gbp(r.sellCosts + r.erc)}），还剩贷款 ${gbp(r.bal)}。` : `住 ${x.N} 年后出租到第 ${H} 年再卖：卖房费用 ${gbp(r.sellCosts + r.erc)}，资本利得税 ${gbp(r.cgt)}，租金所得税合计 ${gbp(r.costs.tax)}。`)
    + (x.dep < 99.5 ? `<br><b>要不要贷款：</b>全款（不贷）的话，买比租多 ${gbp(simulate({...x, dep: 100}).diff)}，对比贷款的 ${gbp(r.diff)}：<b>${simulate({...x, dep: 100}).diff > r.diff ? '全款更好' : '贷款更好'}</b>（贷款利率 ${fmt(x.rFix, 2)}% ${x.rFix > x.rf ? '高于' : '低于'}你的现金回报率 ${fmt(x.rf, 1)}%，所以${x.rFix > x.rf ? '手里有现金时，多付首付比放着更划算' : '放着更划算'}；前提是你愿意把这笔钱锁进房子里，并且留够应急的钱）。` : '')
    + `<br><b>结论（在这组假设下）：</b>买${r.diff >= 0 ? '比租多' : '比租少'} ${gbp(Math.abs(r.diff))}。`
    + (be == null ? '' : (x.gh > be ? `你的房价增长假设（${sg(x.gh, 1)}%）高于盈亏线（${sg(be, 1)}%），所以买占优；` : `你的房价增长假设（${sg(x.gh, 1)}%）低于盈亏线（${sg(be, 1)}%），所以租占优；`) + `<b>房价年增长每差 1 个点，结果差约 ${gk(simulate({...x, gh: x.gh + 1}).diff - r.diff).replace('+', '')}。</b>`);
  // decomposition
  const c = r.costs, rows = [['租房：租金', c.rent, '含' + (x.moveEvery ? '搬家' : '') ], ['买房：按揭利息', c.interest, '本金部分不是成本，是存进房子里的钱'], ['买房：服务费、地租、维修', c.running, ''], ['买房：买入费用（印花税、律师、手续费）', c.buy, ''],
    ['买房：卖出费用、违约金、资本利得税', c.sell, ''], ['买房：房价变化（负号 = 赚）', -c.price, '含新房折价'], ...(H > x.N ? [['出租：租金收入（扣管理费、空置）', -c.rentIn, ''], ['出租：所得税', c.tax, '']] : []), ['买房：占用资金的机会成本（含复利）', -r.opp, '首付和买入费用若不买房，按你的回报率能赚到的钱']];
  const buyTot = c.interest + c.running + c.buy + c.sell - c.price - (H > x.N ? c.rentIn - c.tax : 0) - r.opp;
  $('decomp').innerHTML = '<tr><th>项目</th><th>金额</th><th>说明</th></tr>' + rows.map(a => `<tr><td>${a[0]}</td><td>${gbp(a[1])}</td><td style="text-align:left;color:var(--muted)">${a[2]}</td></tr>`).join('')
    + `<tr style="font-weight:600"><td>买房净成本（上面买房各行相加）</td><td>${gbp(buyTot)}</td><td></td></tr><tr style="font-weight:600"><td>租房总成本</td><td>${gbp(c.rent)}</td><td style="text-align:left">差额 ${gk(c.rent - buyTot)} = 买比租多出的钱</td></tr>`;
  $('decomp_n').innerHTML = `这张表把答案拆成「买房多花了什么、少花了什么」。机会成本一行是倒推出来的（把所有现金流的复利合并），所以一定对得上。<b>如果房价增长为 0，买房的主要代价就是利息、费用和占用的资金；靠的是租金上涨和还本。</b>`;
  scenarios(x); hz(x); tornado(x, r); heat(x); win(x, W); nb(x); finder(); bld();
  $('asof').textContent = '数据到 ' + D.london.flat_to + ' · 利率 ' + D.rates.month;
}

function scenarios(x){
  const Ns = [3, 5, 7], ghs = [-3, -1.5, 0, 2, 5], Hy = Math.max(+$('H').value || 16, 8);
  $('scnHy').textContent = Hy;
  const col = d => { const a = Math.min(.55, Math.abs(d) / 160000); return d >= 0 ? `rgba(44,111,82,${a})` : `rgba(168,56,42,${a})`; };
  const cell = d => `<td style="background:${col(d)}">${d >= 0 ? '+' : '−'}${fmt(Math.abs(d) / 1000, 0)}k</td>`;
  const hdr = '<tr><th>房价年增长 ↓ ／ 住几年 →</th>' + Ns.map(n => `<th>${n} 年</th>`).join('') + '</tr>';
  $('scnA').innerHTML = hdr + ghs.map(g => `<tr><th>${sg(g, 1)}%${g === 0 ? '（不动）' : g < 0 ? '（跌）' : g >= 5 ? '（大涨）' : ''}</th>` + Ns.map(n => cell(simulate({...x, N: n, H: n, gh: g}).diff)).join('') + '</tr>').join('')
    + '<tr style="color:var(--muted)"><th>盈亏平衡房价增长</th>' + Ns.map(n => { const b = solveGh({...x, N: n, H: n}); return `<td>${b == null ? '—' : sg(b, 1) + '%'}</td>`; }).join('') + '</tr>';
  $('scnB').innerHTML = hdr + ghs.map(g => `<tr><th>${sg(g, 1)}%${g === 0 ? '（不动）' : g < 0 ? '（跌）' : g >= 5 ? '（大涨）' : ''}</th>` + Ns.map(n => cell(simulate({...x, N: n, H: Hy, gh: g}).diff)).join('') + '</tr>').join('')
    + '<tr style="color:var(--muted)"><th>盈亏平衡房价增长</th>' + Ns.map(n => { const b = solveGh({...x, N: n, H: Hy}); return `<td>${b == null ? '—' : sg(b, 1) + '%'}</td>`; }).join('') + '</tr>';
  const r = simulate({...x, N: x.N, H: Hy}), c = r.costs;
  $('scn_n').innerHTML = `<b>怎么读：</b>1）<b>住得越久，买越占便宜</b>：前几年的买入费用（约 ${fmt(simulate(x).buyCosts / x.P * 100, 1)}% 的印花税等）和卖出费用被摊薄，还本和租金上涨的作用累积；房价不动时，往往要 ${(() => { const k = Ns.find(n => simulate({...x, N: n, H: n, gh: 0}).diff > 0); return k ? k + ' 年左右' : '7 年以上'; })()}才打平。`
    + `2）<b>房价每年跌 3%</b>（A 表第一行）：3 / 5 / 7 年分别是 ${gk(simulate({...x, N: 3, H: 3, gh: -3}).diff)}、${gk(simulate({...x, N: 5, H: 5, gh: -3}).diff)}、${gk(simulate({...x, N: 7, H: 7, gh: -3}).diff)}。亏的钱没有随年数明显放大：多住的年份里，租房那一边的租金在上涨，抵消了一部分房价下跌；但<b>不管住多久，跌 3%/年都是亏的</b>，这时候租房更划算。`
    + `3）<b>B 表（出租）已经算进去的：</b>租金收入扣管理费 ${$('mgmt').value}% 和空置 ${$('void').value}%，租金所得税 ${$('tInc').value}%（2027 年 4 月起的基本税率）、按揭利息只抵 20%（Section 24），出租期间的按揭利率改成 ${$('rLet').value}%（买房出租按揭，需要银行同意出租），资本利得税（住过的年份和最后 9 个月免税，其余按出租占比征 ${$('cgt').value}%），卖出费用。`
    + `<b>没算进去的：</b>出租许可和房屋安全证书的费用、非居民房东登记、你在香港的生活成本、汇率、出租期间的大修、租客欠租；也<b>没有</b>把「你回香港之后原本要付的住房支出」放进租房那一边（两边都是在香港生活，所以不比）。出租到第 ${Hy} 年，租金收入已经累计 ${gbp(c.rentIn)}、税 ${gbp(c.tax)}；这个数在房价 ${sg(x.gh, 1)}%/年的假设下，买比租多 ${gbp(r.diff)}。`
    + `4）<b>B 比 A 好的原因主要是时间长</b>（多持有的年份里房子在产生租金），不是出租本身神奇；如果出租期间房价不涨又有大修，结果会差很多。`;
}

function hz(x){
  const {g, w, h} = canvas('hz'), mg = {l: 54, r: 12, t: 22, b: 24}, ys = [], lines = [[x.gh - 2, css('--muted')], [x.gh, css('--blue')], [x.gh + 2, css('--amber')]];
  const data = lines.map(([gh]) => { const a = []; for (let n = 1; n <= 15; n++) a.push(simulate({...x, N: n, H: n, gh}).diff / 1000); return a; });
  const all = data.flat(), lo = Math.floor(Math.min(...all, -10) / 50) * 50, hi = Math.ceil(Math.max(...all, 10) / 50) * 50;
  axes(g, w, h, mg, 1, 15, lo, hi, v => Math.round(v) + '年', v => v + 'k', 7, Math.round((hi - lo) / 50));
  const X = n => mg.l + (n - 1) / 14 * (w - mg.l - mg.r), Y = v => h - mg.b - (v - lo) / (hi - lo) * (h - mg.t - mg.b);
  g.strokeStyle = css('--ink'); g.lineWidth = 1.2; g.beginPath(); g.moveTo(mg.l, Y(0)); g.lineTo(w - mg.r, Y(0)); g.stroke();
  data.forEach((a, k) => { g.strokeStyle = lines[k][1]; g.lineWidth = k === 1 ? 2.4 : 1.6; g.beginPath(); a.forEach((v, i) => i ? g.lineTo(X(i + 1), Y(v)) : g.moveTo(X(i + 1), Y(v))); g.stroke();
    g.fillStyle = lines[k][1]; g.textAlign = 'left'; g.fillText(`房价 ${sg(lines[k][0], 1)}%/年`, mg.l + 6 + k * 150, 12); });
  g.strokeStyle = css('--signal'); g.setLineDash([4, 3]); g.beginPath(); g.moveTo(X(x.N), mg.t); g.lineTo(X(x.N), h - mg.b); g.stroke(); g.setLineDash([]);
  const crossing = a => { for (let i = 0; i < a.length; i++) if (a[i] >= 0 && a.slice(i).every(v => v >= 0)) return i + 1; return null; };
  const cs = data.map(crossing);
  $('hz_n').innerHTML = `红色虚线是你选的 ${x.N} 年。按你的假设（蓝线），${cs[1] ? '从第 <b>' + cs[1] + ' 年</b>起买持续优于租' : '15 年内买都没有持续优于租'}；房价每年少涨 2 个点（灰线）${cs[0] ? '要到第 ' + cs[0] + ' 年' : '15 年内都不会'}，多涨 2 个点（橙线）${cs[2] ? '第 ' + cs[2] + ' 年起' : '15 年内都不会'}。`
    + `前几年买是亏的，是因为买入和卖出费用（印花税、律师、中介）约占房价的 ${fmt((simulate(x).buyCosts + simulate(x).sellCosts) / x.P * 100, 1)}%，要靠还本和租金上涨摊薄。`;
}

function tornado(x, r0){
  const base = r0.diff, items = [
    ['房价年增长 ±2 点', {gh: x.gh - 2}, {gh: x.gh + 2}], ['租金年增长 ±2 点', {gr: x.gr - 2}, {gr: x.gr + 2}], ['同类月租 ±10%', {rent0: x.rent0 * 0.9}, {rent0: x.rent0 * 1.1}],
    ['资金回报率 ±1.5 点', {rf: x.rf + 1.5}, {rf: x.rf - 1.5}], ['按揭利率 ±1 点', {rFix: x.rFix + 1, rAfter: x.rAfter + 1}, {rFix: x.rFix - 1, rAfter: x.rAfter - 1}],
    ['服务费 ±50%', {sc0: x.sc0 * 1.5}, {sc0: x.sc0 * 0.5}], ['住的年数 ±2 年', {N: Math.max(1, x.N - 2), H: Math.max(1, x.H - 2)}, {N: x.N + 2, H: x.H + 2}], ['首付 £150k ↔ 全款', {dep: Math.min(100, 150000 / x.P * 100)}, {dep: 100}],
    ['印花税：有其他住宅(+5%) ↔ 首置减免', {ftb: false, addl: true}, {ftb: true, addl: false}]];
  const res = items.map(([n, a, b]) => [n, simulate({...x, ...a}).diff - base, simulate({...x, ...b}).diff - base]).sort((p, q) => Math.max(Math.abs(q[1]), Math.abs(q[2])) - Math.max(Math.abs(p[1]), Math.abs(p[2])));
  const {g, w, h} = canvas('tor'), mg = {l: 176, r: 10, t: 8, b: 22}, mx = Math.ceil(Math.max(...res.flatMap(r => [Math.abs(r[1]), Math.abs(r[2])])) / 20000) * 20000;
  const X = v => mg.l + (v + mx) / (2 * mx) * (w - mg.l - mg.r), bh = (h - mg.t - mg.b) / res.length;
  g.strokeStyle = css('--rule'); g.fillStyle = css('--muted'); g.textAlign = 'center';
  for (let v = -mx; v <= mx; v += mx / 2){ g.beginPath(); g.moveTo(X(v), mg.t); g.lineTo(X(v), h - mg.b); g.stroke(); g.fillText(gk(v).replace('+', ''), X(v), h - mg.b + 14); }
  res.forEach(([n, a, b], i) => { const y = mg.t + i * bh; g.fillStyle = css('--ink-2'); g.textAlign = 'right'; g.fillText(n, mg.l - 6, y + bh / 2 + 4);
    [[a, css('--neg')], [b, css('--pos')]].forEach(([v, col]) => { g.fillStyle = col; g.globalAlpha = .75; g.fillRect(Math.min(X(0), X(v)), y + 3, Math.abs(X(v) - X(0)), bh - 6); g.globalAlpha = 1; }); });
  g.strokeStyle = css('--ink'); g.beginPath(); g.moveTo(X(0), mg.t); g.lineTo(X(0), h - mg.b); g.stroke();
  $('tor_n').innerHTML = `横轴是「买比租多出的钱」相对现在的 ${gk(base)} 的变化。红 = 对买不利的一端，绿 = 有利的一端。排在最上面的就是你最该先弄清楚的假设。<b>${res[0][0]}</b> 的影响最大（${gk(res[0][1])} 到 ${gk(res[0][2])}）。`;
}

function heat(x){
  const ghs = [-3, -1.5, 0, 1.5, 3, 4.5, 6], grs = [0, 1.5, 3, 4.5, 6];
  $('heat').innerHTML = '<tr><th>房价↓ 租金→</th>' + grs.map(v => `<th>${v}%</th>`).join('') + '</tr>' + ghs.map(gh => '<tr><th>' + sg(gh, 1) + '%</th>' + grs.map(gr => {
    const d = simulate({...x, gh, gr}).diff / 1000, a = Math.min(.55, Math.abs(d) / 160);
    return `<td style="background:${d >= 0 ? `rgba(44,111,82,${a})` : `rgba(168,56,42,${a})`}">${d >= 0 ? '+' : '−'}${Math.abs(d).toFixed(0)}</td>`; }).join('') + '</tr>').join('');
  $('heat_n').innerHTML = `其他假设不变，只改房价和租金增长。<b>绿 = 买更划算，红 = 租更划算。</b>两个增长相差越大，结果越偏；房价涨不过租金时，持有越久买越吃亏。参考：伦敦公寓房价 10 年年均 ${sg(cagr(D.london.flat, 120), 1)}%，租金 10 年年均 ${sg(cagr(D.london.rent, 120), 1)}%。`;
}

function win(x, W){
  const mid = arr => { const a = [...arr].sort((p, q) => p - q); return a[Math.floor(a.length / 2)]; }, pc = (arr, p) => { const a = [...arr].sort((u, v) => u - v); return a[Math.min(a.length - 1, Math.floor(p * a.length))]; };
  const d = W.map(w => w.diff), real = W.filter(w => w.realRent);
  $('win_tiles').innerHTML = `<div class="tile"><div class="l">买更划算的起点</div><div class="v">${fmt(d.filter(v => v > 0).length / d.length * 100, 0)}%</div><div class="d">${d.filter(v => v > 0).length} / ${d.length}</div></div>
   <div class="tile"><div class="l">中位数</div><div class="v">${gk(mid(d))}</div><div class="d">10% 分位 ${gk(pc(d, .1))}；90% 分位 ${gk(pc(d, .9))}</div></div>
   <div class="tile"><div class="l">最差起点</div><div class="v bad">${gk(Math.min(...d))}</div><div class="d">${W.find(w => w.diff === Math.min(...d)).start} 买入</div></div>
   <div class="tile"><div class="l">最好起点</div><div class="v good">${gk(Math.max(...d))}</div><div class="d">${W.find(w => w.diff === Math.max(...d)).start} 买入</div></div>`;
  const {g, w, h} = canvas('win'), mg = {l: 54, r: 10, t: 14, b: 22}, k = d.map(v => v / 1000), lo = Math.floor(Math.min(...k, 0) / 50) * 50, hi = Math.ceil(Math.max(...k, 0) / 50) * 50;
  axes(g, w, h, mg, 0, W.length - 1, lo, hi, v => (W[Math.round(v)] || {start: ''}).start.slice(0, 4), v => v + 'k', 6, 4);
  const bw = (w - mg.l - mg.r) / W.length, Y = v => h - mg.b - (v - lo) / (hi - lo) * (h - mg.t - mg.b);
  W.forEach((q, i) => { g.fillStyle = q.diff >= 0 ? css('--pos') : css('--neg'); g.globalAlpha = q.realRent ? .85 : .45; const y0 = Y(0), y1 = Y(q.diff / 1000); g.fillRect(mg.l + i * bw, Math.min(y0, y1), Math.max(bw, 1), Math.abs(y1 - y0)); }); g.globalAlpha = 1;
  g.strokeStyle = css('--ink'); g.beginPath(); g.moveTo(mg.l, Y(0)); g.lineTo(w - mg.r, Y(0)); g.stroke();
  $('win_n').innerHTML = `横轴是买入月份，高度是「住 ${x.N} 年后卖出，买比租多出的钱」。深色 = 用了真实租金指数的窗口（2005 年起买入），浅色 = 租金用你的假设。`
    + `<b>要小心：</b>1996–2007 的上涨期和 2009–2016 的反弹把窗口结果拉得很高，而伦敦公寓最近 10 年名义价格几乎没动。这些窗口的价格走势是<b>一次历史</b>，不是概率分布；相邻窗口大量重叠，独立的只有几个。它能告诉你的是「最坏的情形有多坏」：最差起点 ${gk(Math.min(...d))}。`;
}

function nb(x){
  const T = D.newbuild, price = +$('Pn').value || x.P, pr = +$('Pr').value || x.P, size = +$('size').value;
  const mk = (t, P, scp, gr_, inc) => ({...x, type: t, P, sc0: scp * size, groundRent: gr_, maint: typeDefaults(t).maint, incentive: inc});
  const xn = mk('new', price, +$('scn').value, +$('grn').value, +$('inn').value), xr = mk('resale', pr, +$('scr').value, +$('grr').value, 0);
  const rn = simulate(xn), rr = simulate(xr);
  // The two flats are assumed to rent for the same money, which is the fair like-for-like question: with the same rent, how much extra
  // does the new build have to rent for (a better building, a better EPC) to make up its extra costs? Price is not the lever here:
  // a cheaper flat is a cheaper flat whichever kind it is.
  const f = rent => simulate({...xn, rent0: rent}).diff - rr.diff;
  let lo = x.rent0 * 0.5, hi = x.rent0 * 2.5, need = null;
  if (f(lo) < 0 && f(hi) > 0) { for (let k = 0; k < 50; k++) { const m = (lo + hi) / 2; f(m) > 0 ? (hi = m) : (lo = m); } need = (lo + hi) / 2; }
  const extra = (rr.diff - rn.diff) / Math.max(xn.N, 1);
  $('nb_tiles').innerHTML = `<div class="tile"><div class="l">新房 ${H0(xn)} 年：买 比 租</div><div class="v ${rn.diff >= 0 ? 'good' : 'bad'}">${gk(rn.diff)}</div><div class="d">首次转手折价 ${sg(nbGap(T.rows, xn.H) * xn.nbMult, 1)}%；服务费 ${gbp(xn.sc0)}/年</div></div>
   <div class="tile"><div class="l">二手 ${H0(xr)} 年：买 比 租</div><div class="v ${rr.diff >= 0 ? 'good' : 'bad'}">${gk(rr.diff)}</div><div class="d">服务费 ${gbp(xr.sc0)}/年；地租 ${gbp(xr.groundRent)}/年</div></div>
   <div class="tile"><div class="l">新房 减 二手</div><div class="v ${rn.diff - rr.diff >= 0 ? 'good' : 'bad'}">${gk(rn.diff - rr.diff)}</div><div class="d">${rn.diff >= rr.diff ? '新房更划算' : '二手更划算'}；折合每年 ${gbp(Math.abs(extra))}</div></div>
   <div class="tile"><div class="l">新房的月租要高多少才打平</div><div class="v">${need == null ? '—' : '+' + gbp(Math.max(0, need - x.rent0))}</div><div class="d">${need == null ? '范围内无解' : '同类月租要从 ' + gbp(x.rent0) + ' 到 ' + gbp(need) + '（+' + fmt((need / x.rent0 - 1) * 100, 0) + '%），新房才和二手一样划算'}</div></div>`;
}
const H0 = x => x.H;


let SORT = 'p25';
const RO = {};     // rents the user has typed over the estimate, by row
// A cheap flat rents for less than the borough's average one-bed, a dear one for more. Across the 32 boroughs the one-bed rent rises with the
// average flat price with elasticity ~0.58 (r-squared 0.89); the same slope is applied within a borough, bounded to 0.7-1.3 of the borough figure.
function scaledRent(rent1, price, borough){
  const b = D.boroughs.find(q => q.name.toLowerCase() === (borough || '').toLowerCase());
  if (!rent1) return null;
  const f = b ? Math.max(0.7, Math.min(1.3, Math.pow(price / b.flat_price, D.rent_beta))) : 1;
  return Math.round(rent1 * f * (1 + +$('uplift').value / 100) / 10) * 10;
}
function rowCalc(x, price, rent1, gp, borough, key){
  const est = scaledRent(rent1, price, borough), rent = (key && RO[key]) || est;
  if (!rent) return {rent: null, y: null, d: null};
  const res0 = {est, own: !!(key && RO[key])};
  const xx = {...x, P: price, dep: Math.min(100, +$('depG').value / price * 100), rent0: rent, rFix: ltvRate(), rAfter: ltvRate(), sc0: +$('scp').value * +$('size').value};
  const r = simulate(xx);
  return {...res0, rent, y: rent * 12 / price * 100, d: r.diff, be: solveGh(xx)};
}
function finder(){
  const rcell = (c, key) => c.rent ? `<input class="ro" data-key="${key}" type="number" step="50" value="${c.rent}" title="区级估算 ${gbp(c.est)}；改成你看到的挂牌价" style="width:74px;font:inherit;padding:2px 4px;border:1px solid ${c.own ? 'var(--signal)' : 'var(--rule)'};border-radius:5px;background:var(--panel-2);color:var(--ink);text-align:right">` : '—';
  const x = read(), cap = 390000;
  const sortFn = (key) => (a, b) => key === 'gp' ? (a.gp_min ?? 999) - (b.gp_min ?? 999) : key === 'diff' ? (b._c.d ?? -1e9) - (a._c.d ?? -1e9) : a.p25 - b.p25;
  // 1a developments
  const DV = D.devs.map(d => ({...d})), up = +$('uplift').value / 100;
  $('dv').innerHTML = '<tr><th>楼盘</th><th>开发商</th><th>区</th><th>起价</th><th>在售一居室 / studio（官网列出的）</th><th>到 Green Park</th><th>周边新房供给</th><th>月租（估）</th><th>毛收益率</th><th>5 年买比租</th><th></th></tr>'
    + DV.filter(d => d.from <= 460000).map((d, i) => {
      const open = d.plots.filter(p => !p.flag), price = (open.length ? Math.min(...open.map(p => p.price)) : d.from), c = rowCalc({...x, type: 'new', maint: typeDefaults('new').maint, groundRent: 0, incentive: 0}, price, d.rent1_ons, d.gp_min, d.borough, 'dv:' + d.name);
      const plots = d.plots.length ? d.plots.map(p => `<span style="${p.flag ? 'text-decoration:line-through;color:var(--muted)' : ''}">${p.beds === 0 ? 'studio ' : ''}${gbp(p.price)}${p.floor ? ' ' + p.floor + '楼' : ''}${p.flag ? '（非开放市场）' : ''}</span>`).join('、') : (d.has_plots ? '—' : '官网没有列出具体户型');
      return `<tr><td style="white-space:normal"><a href="${d.url}" style="color:var(--blue)" target="_blank" rel="noopener">${d.name}</a>${d.ready ? '<br><span class="u" style="font-size:11px;color:var(--muted)">' + d.ready + '</span>' : ''}</td><td>${d.dev}</td><td>${d.borough || '—'}</td><td>${gbp(d.from)}${d.has_plots ? '' : '<br><span style="font-size:10.5px;color:var(--muted)">起价未核实</span>'}</td><td style="white-space:normal;text-align:left;font-size:12px">${plots}</td>
      <td>${d.gp_min ? d.gp_min + ' 分' + (d.changes != null ? '（' + d.changes + ' 换乘）' : '') : '—'}</td><td style="color:${d.sup.r >= 5 ? 'var(--neg)' : 'inherit'}">${d.sup.r == null ? '—' : fmt(d.sup.r, 1) + '%（在途 ' + fmt(d.sup.n3p, 0) + '）'}</td><td>${rcell(c, 'dv:' + d.name)}</td><td>${c.y ? fmt(c.y, 1) + '%' : '—'}</td><td style="font-weight:600;color:${c.d == null ? 'inherit' : c.d >= 0 ? 'var(--pos)' : 'var(--neg)'}">${c.d == null ? '—' : gk(c.d)}</td>
      <td><span class="chip" data-k="dv" data-i="${D.devs.indexOf(D.devs.find(q => q.name === d.name))}">用这个</span></td></tr>`
      + ((d.note || d.mkt_yield) ? `<tr><td colspan="11" style="text-align:left;white-space:normal;font-size:12px;color:var(--ink-2);padding-top:0;border-bottom:1px solid var(--rule)">${d.note ? '└ ' + d.note : ''}${d.mkt_yield ? '<br>└ <b>开发商 / 中介宣传的收益率 ' + d.mkt_yield[0] + '%</b>（≈ 月租 ' + gbp(Math.round(price * d.mkt_yield[0] / 1200 / 10) * 10) + '，按 ' + gbp(price) + '）：' + d.mkt_yield[1] + '，' + d.mkt_yield[2] + '。<a href="' + d.mkt_yield[3] + '" style="color:var(--blue)" target="_blank" rel="noopener">来源</a>。营销数字，看作上限。' : ''}</td></tr>` : ''); }).join('');
  $('dv_n').innerHTML = `开发商官网，抓取于 ${D.devs[0].fetched}。<b>小心「起价」：</b>起价常常是最小的户型、共有产权或折扣销售（Eastman Village 的 £271–280k 就是 Discount Market Sale，我划掉了），不一定你能买。有注释的行是我在 2026-10-06 逐个读过官网的；没有注释的没有读过。官网基本都不列服务费和租期，<b>买之前必须向开发商要</b>（页面里服务费用的是默认假设）。`
    + `<b>周边新房供给</b> = 1 公里内近 3 年新房成交占现有家庭数的百分比，括号是在途的套数（棕地登记）：红色 ≥ 5% 表示周边还在大量新增同类房，二手价和租金承压（Kidbrooke、Hendon、Hayes 偏高；Streatham、Raynes Park、Sterling Place 附近很低）。`
    + `「5 年买比租」按你填的假设和<b>新房首次转手折价</b>算；Barratt 才有逐套价格，其他开发商只有起价，用起价算，偏乐观。`;
  // 1b station areas
  const AR = D.areas.filter(a => a.p25 >= 220000 && a.p25 <= 440000 && (a.gp_min == null || a.gp_min <= 60) && a.n >= 10).map(a => ({...a, _c: rowCalc({...x, type: 'resale'}, Math.round(a.p25 / 5000) * 5000, a.rent1_ons, a.gp_min, a.district, 'ar:' + a.station)})).sort(sortFn(SORT));
  $('ar').innerHTML = '<tr><th>地铁站</th><th>区</th><th>Zone</th><th>楼 / 成交</th><th>价格 25% 分位</th><th>中位</th><th>同户转手年化</th><th>到 Green Park</th><th>月租（估）</th><th>毛收益率</th><th>5 年买比租</th><th></th></tr>'
    + AR.map(a => `<tr style="${a.p25 <= 330000 ? '' : a.p25 <= cap ? '' : 'opacity:.6'}"><td>${a.station}</td><td>${a.district}</td><td>${a.zone}</td><td>${a.buildings} / ${a.n}</td><td style="font-weight:${a.p25 <= cap ? 600 : 400}">${gbp(a.p25)}</td><td>${gbp(a.med)}</td><td>${a.ann == null ? '—' : sg(a.ann, 1) + '%（' + a.pairs + '）'}</td><td>${a.gp_min ? fmt(a.gp_min, 0) + ' 分' : '—'}</td>
      <td>${rcell(a._c, 'ar:' + a.station)}</td><td>${a._c.y ? fmt(a._c.y, 1) + '%' : '—'}</td><td style="font-weight:600;color:${a._c.d == null ? 'inherit' : a._c.d >= 0 ? 'var(--pos)' : 'var(--neg)'}">${a._c.d == null ? '—' : gk(a._c.d)}</td><td><span class="chip" data-k="ar" data-i="${D.areas.indexOf(D.areas.find(q => q.station === a.station))}">用这个</span></td></tr>`).join('');
  $('ar_n').innerHTML = `${AR.length} 个站（25% 分位 £220–440k、到 Green Park ≤ 60 分、近两年二手成交 ≥ 25 笔，或你点名的站）。25% 分位低于 £220k 的站没列：那多半是共有产权的份额成交，价格不是整套房的价格。价格是<b>楼龄 13 年内的楼里所有户型的二手成交</b>：Price Paid 没有面积，25% 分位大致是一居室或小户型的价格，不是一居室的精确价。`
    + `<b>同户转手年化</b>是同一套房前后两次二手成交（2016 年起的前一次、2023 年起的后一次）的年化涨幅中位数，括号里是配对数；少于 15 对不显示。凡是有数据的，都在 −3% 到 +0.5% 之间：<b>这类楼的二手价这些年基本没涨</b>。`
    + `租金 = 区一居室均值按价格缩放：同一区里便宜的楼租金也低（全伦敦各区的一居室租金随房价的弹性是 0.58）。`;
  // 1c older stock
  const OD = D.older.map(o => ({...o, gp_min: o.gp_min, _c: rowCalc({...x, type: 'resale'}, Math.round(o.p25 / 5000) * 5000, o.rent1_ons, o.gp_min, o.district, 'od:' + o.name)})).sort(sortFn(SORT));
  $('od').innerHTML = '<tr><th>片区</th><th>区</th><th>近两年公寓成交</th><th>25% 分位</th><th>中位</th><th>其中新楼</th><th>到 Green Park</th><th>月租（估）</th><th>毛收益率</th><th>5 年买比租</th><th></th></tr>'
    + OD.map(o => `<tr><td style="white-space:normal">${o.name}<br><span style="font-size:11px;color:var(--muted)">${o.sectors.join(' ')}</span></td><td>${o.district}</td><td>${o.n}</td><td style="font-weight:600">${gbp(o.p25)}</td><td>${gbp(o.med)}</td><td>${fmt(o.newshare * 100, 0)}%</td><td>${o.gp_min ? fmt(o.gp_min, 0) + ' 分' : '—'}</td><td>${rcell(o._c, 'od:' + o.name)}</td><td>${o._c.y ? fmt(o._c.y, 1) + '%' : '—'}</td>
      <td style="font-weight:600;color:${o._c.d == null ? 'inherit' : o._c.d >= 0 ? 'var(--pos)' : 'var(--neg)'}">${o._c.d == null ? '—' : gk(o._c.d)}</td><td><span class="chip" data-k="od" data-i="${D.older.indexOf(D.older.find(q => q.name === o.name))}">用这个</span></td></tr>`).join('');
  $('od_n').innerHTML = `这几个区的公寓<b>绝大多数是老房（维多利亚或战后的改建、老公寓楼）</b>，Price Paid 里新楼占比只有 1%（Raynes Park、Streatham）到 45%（Hendon / Colindale）。你要的是 10 年内的楼，这里的价格只能当「这个区一居室大概多少钱」的参考；<b>老房的租约年限、外墙和服务费风险比新楼更需要逐套核实</b>（租约 80 年以下续约很贵；2000 年以前的楼没有统一的外墙检查）。`
    + `想在这几个区里找 10 年内的新楼：Raynes Park 有 Raynes Place（Fairview，2027 年推出）、Motspur Park 的 Sterling Place；Streatham 有 Streatham Common Junction 和 Gaumont Place 一带（Streatham Hill，2017–18 年的楼，二手 £310k 起）；Harrow 有 Eastman Village 和 Hargrave Drive 一带；这些在上面的表 1a、1b 里。`;
  for (const inp of document.querySelectorAll('#find input.ro')) inp.addEventListener('change', () => { const v = +inp.value; if (v > 0) RO[inp.dataset.key] = v; else delete RO[inp.dataset.key]; finder(); });
  for (const c of document.querySelectorAll('#find .chip[data-k]')) c.addEventListener('click', () => {
    const k = c.dataset.k, i = +c.dataset.i, up2 = +$('uplift').value / 100; let P, r1, nm, t = 'resale';
    if (k === 'dv'){ const d = D.devs[i], open = d.plots.filter(p => !p.flag); P = open.length ? Math.min(...open.map(p => p.price)) : d.from; r1 = d.rent1_ons; t = 'new'; $('Pn').value = P; }
    else if (k === 'ar'){ const a = D.areas[i]; P = Math.round(a.p25 / 5000) * 5000; r1 = a.rent1_ons; $('Pr').value = P; }
    else { const o = D.older[i]; P = Math.round(o.p25 / 5000) * 5000; r1 = o.rent1_ons; $('Pr').value = P; }
    $('type').value = t; const d2 = typeDefaults(t); $('scp').value = d2.scp; $('ground').value = d2.ground; $('maint').value = d2.maint;
    $('P').value = P; $('size').value = 500; if (r1) $('rent0').value = Math.round(((k === 'dv' ? RO['dv:' + D.devs[i].name] : k === 'ar' ? RO['ar:' + D.areas[i].station] : RO['od:' + D.older[i].name]) || scaledRent(r1, P, k === 'dv' ? D.devs[i].borough : k === 'ar' ? D.areas[i].district : D.older[i].district)) / 50) * 50;
    const v = ltvRate().toFixed(2); $('rFix').value = v; $('rAfter').value = v; draw(); $('P').scrollIntoView({block: 'center'}); });
}


let B = null, BSHOW = 60;
const BAGE = b => 2026.58 - (+b.first.slice(0, 4) + (+b.first.slice(5, 7) - 1) / 12);
// the low end of what the development's flats resold for in the last 3 years stands in for a one-bed (Price Paid has no bedrooms)
const BREF = b => b.n36 >= 6 ? b.p36_p25 : b.n36 >= 3 ? b.p36_lo : null;
const BNAME = b => b.name || (b.street + ' 一带');
function bld(){
  if (!B) return;
  const x = read(), q = $('bf_q').value.trim().toLowerCase(), minU = +$('bf_u').value, minLv = +$('bf_lv').value, minBud = +$('bf_bud').value, minLiq = +$('bf_liq').value, maxGp = +$('bf_gp').value, noHa = $('bf_kind').value === 'noha', so = $('bf_sort').value;
  let L = B.filter(b => b.units >= minU && (minLv <= 0 || (b.lv_med != null && b.lv_med >= minLv)) && b.in_budget >= minBud && b.n24 >= minLiq && (b.gp_min == null || b.gp_min <= maxGp)
    && !(noHa && (b.kind === 'ha' || b.kind === 'btr'))
    && (!q || (BNAME(b) + ' ' + b.district + ' ' + b.station + ' ' + (b.dev_name || '') + ' ' + (b.dev_hv || '') + ' ' + (b.hv ? b.hv.name : '') + ' ' + b.street).toLowerCase().includes(q)));
  const nb = D.boroughs, pr = b => { const r = BREF(b); return r == null ? null : Math.round(r / 5000) * 5000; };
  L = L.map(b => { const P = pr(b), bo = nb.find(z => z.name.toLowerCase() === b.district.toLowerCase());
    return {...b, ref: BREF(b), _c: P && bo ? rowCalc({...x, type: 'resale'}, P, bo.rent1, b.gp_min, b.district, 'bd:' + b.id) : {rent: null, y: null, d: null}}; });
  const cmp = {n24: (a, c) => c.n24 - a.n24 || c.n36 - a.n36, ref: (a, c) => (a.ref ?? 1e12) - (c.ref ?? 1e12), gp: (a, c) => (a.gp_min ?? 999) - (c.gp_min ?? 999),
    ann: (a, c) => (c.ann ?? -99) - (a.ann ?? -99), loss: (a, c) => (a.loss ?? 999) - (c.loss ?? 999),
    rate: (a, c) => ((c.hv && c.hv.rating) || 0) - ((a.hv && a.hv.rating) || 0), diff: (a, c) => (c._c.d ?? -1e9) - (a._c.d ?? -1e9)}[so];
  L.sort(cmp);
  $('bf_sum').innerHTML = `共 <b>${B.length.toLocaleString()}</b> 个开发项目（含单栋小楼）；按你的条件剩 <b>${L.length}</b> 个${L.length > BSHOW ? '，先显示前 ' + BSHOW + ' 个' : ''}。`;
  const lossCell = b => b.loss == null ? '—' : `<span style="color:${b.loss >= 60 ? 'var(--neg)' : b.loss <= 25 ? 'var(--pos)' : 'inherit'}">${fmt(b.loss, 0)}%</span>`;
  $('bt').innerHTML = '<tr><th>开发项目</th><th>开发商 · 住户评分</th><th>规模 · 楼层</th><th>地铁站 · 通勤</th><th>楼龄</th><th>二手成交<br>12月 / 24月</th><th>近 3 年转手价<br>低 · 中位 · 高（笔）</th><th>£250–390k<br>的笔数</th><th>当年新房中位 → 现转手中位</th><th>同一套房转手<br>年化（配对）</th><th>亏本<br>转手</th><th>同片区旧房 中位</th><th>参考价</th><th>月租（估）</th><th>毛收益率</th><th>5 年买比租</th><th></th></tr>'
    + L.slice(0, BSHOW).map(b => { const chg = b.p36_med && b.new_med ? (b.p36_med / b.new_med - 1) * 100 : null, vsOld = b.p36_med && b.old_med ? (b.p36_med / b.old_med - 1) * 100 : null, age = BAGE(b), hv = b.hv;
      const dev = b.dev_hv || (hv && hv.developer) || b.dev_name || '—';
      return `<tr><td style="white-space:normal;text-align:left"><b>${BNAME(b)}</b><br><span style="font-size:11px;color:var(--muted)">${b.district}${hv ? ' · <a href="https://www.homeviews.com/development/' + hv.slug + '" target="_blank" rel="noopener" style="color:var(--blue)">HomeViews：' + hv.name + '</a>' : ''}</span></td>
      <td style="white-space:normal">${dev}${b.kind === 'ha' ? '<br><span style="font-size:11px;color:var(--neg)">住房协会</span>' : b.kind === 'btr' ? '<br><span style="font-size:11px;color:var(--neg)">租赁型房东</span>' : ''}<br><span style="font-size:11px;color:var(--muted)">${hv && hv.rating ? '★ ' + hv.rating.toFixed(1) + '（' + hv.reviews + ' 条；管理 ' + (hv.management ?? '—') + '）' : '无评分'}</span></td>
      <td style="white-space:normal">${b.units} 套 · ${b.blocks} 栋<br><span style="font-size:11px;color:var(--muted)">${b.lv_med != null ? '中位 ' + fmt(b.lv_med, 0) + ' 层（最高 ' + fmt(b.lv_max, 0) + '）' : '层数未知'}${hv && hv.homes ? '；整个项目约 ' + hv.homes.toLocaleString() + ' 套' : ''}</span></td>
      <td style="white-space:normal">${b.station}（${fmt(b.walk_m, 0)} 米，Z${b.zone}）<br><span style="font-size:11px;color:var(--muted)">${b.gp_min ? fmt(b.gp_min, 0) + ' 分到 Green Park' : '—'}</span></td>
      <td style="white-space:normal">${b.first} 起<br><span style="font-size:11px;color:var(--muted)">${fmt(age, 0)} 年${b.still_new ? ' · 仍在卖新房' : ''}</span></td>
      <td>${b.n12} / ${b.n24}<br><span style="font-size:11px;color:var(--muted)">每年约 ${fmt(b.turn12, 0)}% 的新房转手</span></td>
      <td style="white-space:normal">${gbp(b.p36_lo).replace('£', '')} · <b>${gbp(b.p36_med)}</b> · ${gbp(b.p36_hi).replace('£', '')}（${b.n36}）</td><td>${b.in_budget}</td>
      <td style="white-space:normal">${gbp(b.new_med)} → ${b.p36_med ? gbp(b.p36_med) : '—'}${chg == null ? '' : '<br><span style="font-size:11px;color:' + (chg >= 0 ? 'var(--pos)' : 'var(--neg)') + '">' + sg(chg, 0) + '%</span>'}</td>
      <td style="white-space:normal">${b.ann == null ? '—' : sg(b.ann, 1) + '%（' + b.pairs + '）'}${b.ex_ann == null ? '' : '<br><span style="font-size:11px;color:var(--muted)">扣区指数 ' + sg(b.ex_ann, 1) + '%</span>'}</td><td>${lossCell(b)}</td>
      <td style="white-space:normal">${b.old_med ? gbp(b.old_med) + '<br><span style="font-size:11px;color:var(--muted)">本项目 ' + sg(vsOld, 0) + '%</span>' : '—'}</td>
      <td style="font-weight:600">${b.ref ? gbp(b.ref) : '—'}</td><td>${rcellB(b._c, 'bd:' + b.id)}</td><td>${b._c.y ? fmt(b._c.y, 1) + '%' : '—'}</td>
      <td style="font-weight:600;color:${b._c.d == null ? 'inherit' : b._c.d >= 0 ? 'var(--pos)' : 'var(--neg)'}">${b._c.d == null ? '—' : gk(b._c.d)}</td><td>${b.ref ? '<span class="chip" data-bk="' + b.id + '">用这个</span>' : ''}</td></tr>`; }).join('');
  $('bf_more').style.display = L.length > BSHOW ? '' : 'none';
  const withLoss = B.filter(b => b.loss != null && b.units >= 100), med = a => { const v = a.slice().sort((p, q) => p - q); return v[Math.floor(v.length / 2)]; };
  $('bt_n').innerHTML = `<b>怎么读：</b>`
    + `<b>项目</b>是相邻 180 米内、首批新房成交相差不到 3 年的楼栋合并（带「一带」的是没有查到项目名，用主街名代替）。<b>开发商和住户评分</b>来自 HomeViews：它的开发项目名单按名字和位置对到这里的项目，对上的名字写在项目名下面，<b>如果名字对不上，说明匹配错了</b>。评分是住户自己写的，容易偏向极端；管理分最能反映服务费和物业问题。<b>住房协会</b>（L&Q、Peabody、Notting Hill Genesis 等）主导的项目，社会住房和共有产权占比可能高，价格和邻里都不同，可以在上面的下拉里排除。`
    + `</p><p class="note"><b>楼层</b>来自 OpenStreetMap 的层数标签（项目内楼栋的中位数，很多项目只有一部分楼栋有标签），没有标签的写「层数未知」。<b>二手成交</b>是这个项目所有楼栋已经转手的套数，越多越好卖、价格越有参考价值。<b>近 3 年转手价</b>含所有户型；Price Paid 没有卧室数，<b>「参考价」取成交价的下四分位（笔数 ≥ 6），不足就取最低价（≥ 3 笔）</b>，大致相当于一居室或小户型。右边的月租和 5 年买比租用这个价，租金按区一居室均值缩放，可以直接改。`
    + `</p><p class="note"><b>同一套房转手</b>：2016 年后首次作为新房售出、现在已经转手的同一套房，年化涨跌的中位数；「扣区指数」是减去同区公寓指数同期涨幅后的结果。<b>亏本转手</b>是转手价低于当年新房价的比例（名义，没算通胀和买卖费用，当年新房价还含新房溢价和开发商优惠）：<b>规模 ≥100 套且有数据的 ${withLoss.length} 个项目里，中位数是 ${fmt(med(withLoss.map(b => b.loss)), 0)}%</b>。这和第 6 节测出的新房首次转手折价一致，是新房的共性，不是个别项目的问题。`
    + `</p><p class="note"><b>同片区旧房</b>是同一个邮编区里、不属于这些楼的公寓 2024 年以来的二手成交中位价（所有户型，至少 15 笔）；户型结构不同，只作大致对照。<b>看不到的东西</b>（选定项目后必须自己查）：服务费、地租、租约年限（2025 年起 Rightmove、Zoopla 的挂牌页必须写）；外墙整改和 EWS1；项目里有多少是共有产权、社会租赁或批量买入（Price Paid 看不出来）；这个项目现在有几套在挂牌、挂牌价比近期成交高多少。<b>样本限制：</b>Price Paid 登记有 2–3 个月滞后；只含 2016 年后首次作为新房售出且 15 套以上的楼；楼龄不足 4 年的项目多半还在卖一手房，二手价格发现不充分。`;
  for (const inp of document.querySelectorAll('#bt input.ro')) inp.addEventListener('change', () => { const v = +inp.value; if (v > 0) RO[inp.dataset.key] = v; else delete RO[inp.dataset.key]; bld(); });
  for (const c of document.querySelectorAll('#bt .chip[data-bk]')) c.addEventListener('click', () => {
    const b = B.find(z => z.id === c.dataset.bk), P = Math.round(BREF(b) / 5000) * 5000, bo = D.boroughs.find(z => z.name.toLowerCase() === b.district.toLowerCase());
    $('type').value = 'resale'; const d2 = typeDefaults('resale'); $('scp').value = d2.scp; $('ground').value = d2.ground; $('maint').value = d2.maint;
    $('P').value = P; $('Pr').value = P; $('size').value = 500; if (bo){ $('bor').value = bo.code; $('rent0').value = Math.round((RO['bd:' + b.id] || scaledRent(bo.rent1, P, bo.name)) / 50) * 50; }
    const v = ltvRate().toFixed(2); $('rFix').value = v; $('rAfter').value = v; draw(); $('P').scrollIntoView({block: 'center'}); });
}
function rcellB(c, key){ return c.rent ? `<input class="ro" data-key="${key}" type="number" step="50" value="${c.rent}" title="区级估算 ${gbp(c.est)}；改成你看到的挂牌价" style="width:74px;font:inherit;padding:2px 4px;border:1px solid ${c.own ? 'var(--signal)' : 'var(--rule)'};border-radius:5px;background:var(--panel-2);color:var(--ink);text-align:right">` : '—'; }

function markets(){
  const M = D.markets, up = +$('uplift').value / 100, cap = 390000;
  $('mk').innerHTML = '<tr><th>片区</th><th>区</th><th>二手 中位价</th><th>二手 25–75%</th><th>成交数</th><th>新房 中位价</th><th>面积 ft²</th><th>每平方尺：2016–18 → 2025–26</th><th>月租（估）</th><th>毛收益率</th><th>到 Green Park</th><th></th></tr>'
    + M.map((m, i) => { const rent = scaledRent(m.rent1_ons, m.ex_price || 0, m.district), ok = m.ex_price && m.ex_price <= cap, y = rent && m.ex_price ? rent * 12 / m.ex_price * 100 : null;
      return `<tr style="${ok ? '' : 'opacity:.55'}"><td>${m.market}</td><td>${m.district}</td><td style="font-weight:${ok ? 600 : 400}">${m.ex_price ? gbp(m.ex_price) : '—'}</td><td>${m.ex_p25 ? gbp(m.ex_p25).replace('£', '') + '–' + gbp(m.ex_p75).replace('£', '') : '—'}</td><td>${m.ex_n}</td>
      <td style="${m.new_price && m.new_price <= cap ? 'font-weight:600' : ''}">${m.new_price ? gbp(m.new_price) + '（' + m.new_n + '）' : '—'}</td><td>${m.ex_sqft ? fmt(m.ex_sqft, 0) : '—'}</td><td>${m.psf_early && m.psf_late ? '£' + fmt(m.psf_early, 0) + ' → £' + fmt(m.psf_late, 0) + '（' + sg((m.psf_late / m.psf_early - 1) * 100, 0) + '%）' : '—'}</td><td>${rent ? gbp(rent) : '—'}</td><td>${y ? fmt(y, 1) + '%' : '—'}</td><td>${m.gp_min ? fmt(m.gp_min, 0) + ' 分' : '—'}${m.zone ? '（Z' + m.zone + '）' : ''}</td>
      <td><span class="chip" data-i="${i}" data-t="resale">用二手</span>${m.new_price ? ' <span class="chip" data-i="' + i + '" data-t="new">用新房</span>' : ''}</td></tr>`; }).join('');
  for (const c of document.querySelectorAll('#mk .chip')) c.addEventListener('click', () => {
    const m = M[+c.dataset.i], isNew = c.dataset.t === 'new', b = D.boroughs.find(b => b.name.toLowerCase() === m.district.toLowerCase());
    $('type').value = c.dataset.t; const d = typeDefaults(c.dataset.t); $('scp').value = d.scp; $('ground').value = d.ground; $('maint').value = d.maint;
    $('P').value = Math.round((isNew ? m.new_price : m.ex_price) / 5000) * 5000; $('size').value = Math.round(isNew ? (m.new_sqft || m.ex_sqft) : m.ex_sqft);
    if (b){ $('bor').value = b.code; $('rent0').value = Math.round(scaledRent(b.rent1, +$('P').value, b.name) / 50) * 50; }
    $('Pr').value = Math.round((m.ex_price || m.new_price) / 5000) * 5000; if (m.new_price) $('Pn').value = Math.round(m.new_price / 5000) * 5000;
    const v = ltvRate().toFixed(2); $('rFix').value = v; $('rAfter').value = v; draw(); $('bor').scrollIntoView({block: 'center'}); });
  const inb = M.filter(m => m.ex_price && m.ex_price <= cap);
  $('mk_n').innerHTML = `${inb.length} 个片区的二手一居室中位价在 £${fmt(cap / 1000, 0)}k 以内（加粗）；<b>新房价格在 £390k 以内的只有 ${M.filter(m => m.new_price && m.new_price <= cap).map(m => m.market).join('、') || '—'}</b>，其余新房从 £400k 起。`
    + `<b>怎么看收益率：</b>毛收益率 = 月租×12÷价格，还没扣服务费（约 £2,400/年，占房价 0.7–0.8%）、地租、维修和空置。<b>月租是估算，不是挂牌价</b>：新建大楼带健身房、礼宾的租金通常高于该区一居室平均，你要去 Rightmove / Zoopla 上看同一栋楼的实际挂牌。`
    + `<b>价格走势：</b>这些片区二手一居室的每平方尺价格 2016 年以来基本没涨，有的还跌了，所以默认房价年增长取 0%，不是 2%。<b>样本说明：</b>只含「配上 EPC 面积」的成交（${D.markets.reduce((s_, m) => s_ + m.ex_n + m.new_n, 0).toLocaleString()} 笔），studio 在里面混着（面积 33–40 平方米）；价格是成交价不是挂牌价。`;
}
function tables(){
  const T = D.newbuild;
  $('nbt').innerHTML = '<tr><th>持有年数</th><th>新房首次转手（相对区公寓均价）</th><th>二手转手（同样比较）</th><th>差（新房多放弃）</th><th>90% 区间</th><th>配对数 新/二手</th></tr>'
    + T.rows.map(r => `<tr><td>${r.years}</td><td>${sg(r.new_median, 1)}%</td><td>${sg(r.resale_median, 1)}%</td><td style="font-weight:600">${sg(r.gap, 1)}%</td><td>${sg(r.gap_lo, 1)} … ${sg(r.gap_hi, 1)}</td><td>${r.n_new.toLocaleString()} / ${r.n_resale.toLocaleString()}</td></tr>`).join('');
  $('nbt_n').innerHTML = `${T.from} 年以后的伦敦公寓，共 ${T.pairs_new.toLocaleString()} 对「新房→转手」和 ${T.pairs_resale.toLocaleString()} 对「二手→二手」。<b>持有 3–8 年，新房比同区二手多放弃约 5–6%</b>，区间很窄，在 2010–19 和 2015 年后两个子时期都成立。`
    + `<b>怎么读：</b>这是「同一价位买新房 vs 买二手」要承受的额外损失，不是新房的买入溢价本身。<b>局限：</b>1）开发商的补贴（代付印花税、现金返还）不在成交价里，所以真实的折价比这里小；2）新房集中在新开发的片区，片区之间的差异没有被区指数完全去掉；3）公寓的整体涨幅是 2010 年后的，不保证以后。`;
  const R = D.rates;
  $('assume').innerHTML = '<tr><th>假设</th><th>默认</th><th>依据</th></tr>' + [
    ['按揭利率', `${R.mort5y75}%（5 年固定，75% 首付）；2 年固定 ${R.mort2y75}%；90% 首付 ${R.mort2y90}%`, `Bank of England 新增固定利率按揭月度平均（${R.month}）。实际利率因人而异：<b>签证持有人、境外收入、小户型会更高</b>，请换成经纪人的报价`],
    ['资金回报率', '3.5% 税后', `5 年期国债收益率 ${fmt(R.gilt5y, 2)}%（税前）；按 20% 税率约 3.7%，40% 税率约 2.8%。若你的钱本来就会投资风险资产，回报率应更高，买的吸引力随之下降`],
    ['房价增长', '0% / 年（你的片区）', `伦敦公寓过去 10 年名义年均 ${sg(cagr(D.london.flat, 120), 1)}%，20 年 ${sg(cagr(D.london.flat, 240), 1)}%，30 年 ${sg(cagr(D.london.flat, 360), 1)}%（UK HPI）。市场雷达对全伦敦未来 12 个月给的是中位 +2.5%`],
    ['租金增长', '3% / 年', `ONS 私人租金指数：伦敦 2005 年起年均约 ${sg(cagr(D.london.rent, 12 * 20), 1)}%，最近 10 年 ${sg(cagr(D.london.rent, 120), 1)}%；市场雷达 2e 对未来给出 0–5% 的区间`],
    ['同类公寓月租', '£2,000', '没有公开的新签约租金数据。ONS 的租金是整个出租存量的平均，比新租约低。<b>请用真实挂牌价</b>'],
    ['印花税', 'SDLT 标准税率；首置：30 万以内 0%、30–50 万 5%；有其他住宅 +5%；非税务居民 +2%', '<a href="https://www.gov.uk/stamp-duty-land-tax/residential-property-rates" style="color:var(--blue)">gov.uk 印花税</a>；2025 年 4 月起的税率。首置减免要求<b>全球范围</b>从未拥有住宅，如果你在香港有房，不符合'],
    ['服务费', '二手 £4.0/平方英尺，新房 £5.5/平方英尺；每年涨 5%', `Hamptons 2025：伦敦公寓平均 £2,801/年，同比 +6.4%，5 年 +41%；新建公寓约 £4.5–6.5/平方英尺。<b>大楼配套（健身房、礼宾）会再加 24–39%</b>`],
    ['地租', '二手 £250，新房 £0', '2022 年 6 月后的新租约地租为零（Leasing Reform (Ground Rent) Act 2022）。2026 年 1 月草案拟把现存租约的地租封顶在 £250，尚未成为法律'],
    ['维修', '二手 0.30% / 年，新房 0.15%', '<b>我的估计，没有公开来源</b>。公寓的外墙、公共部分已经含在服务费里，这里只算室内'],
    ['买入费用', '律师 £2,500 + 验房 £600 + 按揭手续费 £1,500', '典型区间，请以报价为准'],
    ['卖出费用', '中介 1.5%（含增值税）+ £1,900', '伦敦公寓典型 1–2% + 增值税'],
    ['出租税', '租金所得税 22%，利息只抵 20%', '2025 年秋季预算：2027 年 4 月起财产收入税率 +2 个点（基本 22%、较高 42%）；按揭利息只享 20% 税收抵免（Section 24）'],
    ['卖出的资本利得税', '住满就卖：免；出租后再卖：按出租年数占比征税，税率 24%', '主要住所减免（住过的年份 + 最后 9 个月）；非税务居民出售英国住宅要报税，60 天内缴'],
    ['新房转手折价', '实测 5–6%（3–8 年）', 'Price Paid 的同址配对，见第 6 节'],
    ['出租期间', '管理费 15%、空置 4%', '伦敦全管理中介约 12–15% + 增值税；这里粗略合并']].map(r => `<tr><td>${r[0]}</td><td style="text-align:left;white-space:normal">${r[1]}</td><td style="text-align:left;white-space:normal;color:var(--ink-2)">${r[2]}</td></tr>`).join('');
  $('beyond').innerHTML = [
    ['按揭资格', '签证剩余时长、境外收入证明、首付要求（常见 25% 以上）和利率加价，直接决定你能不能买、买多贵。先找经纪人拿「原则性批准」，再用这里的数字。'],
    ['灵活性', `你 2027–2032 必须住在伦敦，但<b>租房可以随时换区、换房</b>；买房一旦成交，退出要花 ${fmt((simulate(read()).sellCosts / read().P) * 100, 1)}% 的卖房费用，还可能碰上市场低点。工作变动或身份不确定时，这个选择权值钱，模型没有给它定价。`],
    ['租客权益法', '2026 年 5 月 1 日起 Section 21 废除、租约变成无固定期限：租客不会因为「房东要卖」被赶走，租房的稳定性比以前高；但房东可能提价到市场租金（每年一次）。'],
    ['建筑安全和租约年限', '2000 年代后的高层公寓要查外墙（EWS1）、整改费用谁出；租约剩余少于 80 年，延期的费用会显著上升。这些会让「便宜的公寓」其实很贵，应在看房阶段问清楚。'],
    ['你不在英国的那几年', '回香港后若出租，要用非居民房东计划、可能需要出租许可、房屋安全证书；房东收租的麻烦和税务在表面收益上没有体现。'],
    ['孩子 2043 年读中学', '如果打算回来，是否还住这里、学区在哪，会决定持有到第 16 年是否合理。第一阶段（住 5 年）的买 vs 租不受它影响，但「之后出租」的方案会。']].map(([a, b]) => `<p class="note"><b>${a}。</b>${b}</p>`).join('');
  $('srcs').innerHTML = `数据：UK HPI（Land Registry）、ONS 私人租金指数、Bank of England、HM Land Registry Price Paid（新房折价）、Hamptons Service Charge Index 2025、gov.uk（SDLT）、2025 年秋季预算。生成于 ${D.generated}。`;
}

function init(){
  $('bor').innerHTML = '<option value="">全伦敦（一居室均值）</option>' + D.boroughs.map(b => `<option value="${b.code}">${b.name}（一居室 £${fmt(b.rent1)}）</option>`).join('');
  $('bor').addEventListener('change', () => { const b = D.boroughs.find(b => b.code === $('bor').value); const r1 = b ? b.rent1 : D.boroughs.reduce((s, q) => s + q.rent1, 0) / D.boroughs.length; $('rent0').value = Math.round(r1 * (1 + +$('uplift').value / 100) / 50) * 50; draw(); });
  $('uplift').addEventListener('change', () => $('bor').dispatchEvent(new Event('change')));
  const L = D.london; const rr = ltvRate(); $('rFix').value = rr.toFixed(2); $('rAfter').value = rr.toFixed(2);
  const td = typeDefaults('resale'); $('scp').value = td.scp; $('ground').value = td.ground; $('maint').value = td.maint;
  $('bor').value = 'E09000003'; $('bor').dispatchEvent(new Event('change'));
  $('Pn').value = 366600; $('Pr').value = 330000;
  const ghh = cagr(L.flat, 120);
  $('scen').innerHTML = [['悲观：房价 −3%、租金 +1%', -3, 1], ['基准：房价 0%、租金 +3%', 0, 3], ['温和：房价 +2%、租金 +3%', 2, 3], ['乐观：房价 +5%、租金 +4.5%', 5, 4.5]].map(([t, a, b]) => `<span class="chip" data-gh="${a}" data-gr="${b}">${t}</span>`).join('')
    + `<span class="note" style="margin:0 0 0 6px">参考：伦敦公寓过去 10 年 ${sg(ghh, 1)}%/年</span>`;
  for (const c of document.querySelectorAll('.chip')) c.addEventListener('click', () => { $('gh').value = c.dataset.gh; $('gr').value = c.dataset.gr; draw(); });
  $('type').addEventListener('change', () => { const d = typeDefaults($('type').value); $('scp').value = d.scp; $('ground').value = d.ground; $('maint').value = d.maint; draw(); });
  for (const id of ['depG', 'P', 'fix']) $(id).addEventListener('change', () => { const v = ltvRate().toFixed(2); $('rFix').value = v; $('rAfter').value = v; draw(); });
  $('after').addEventListener('change', () => { $('Hwrap').style.display = $('after').value === 'let' ? '' : 'none'; draw(); });
  $('Hwrap').style.display = 'none';
  for (const el of document.querySelectorAll('input, select')) if (!['depG', 'fix', 'bor', 'type', 'after', 'uplift'].includes(el.id)) el.addEventListener('input', draw);
  for (const c of document.querySelectorAll('#findsort .chip')) c.addEventListener('click', () => { SORT = c.dataset.s; finder(); });
  markets(); tables(); draw();
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(draw, 150); });
}
fetch('rentbuy.json').then(r => r.json()).then(d => { D = d; init(); return fetch('projects.json'); }).then(r => r.json()).then(b => {
  B = b;
  for (const id of ['bf_u', 'bf_lv', 'bf_bud', 'bf_liq', 'bf_gp', 'bf_kind', 'bf_q', 'bf_sort']) $(id).addEventListener('input', () => { BSHOW = 60; bld(); });
  $('bf_more').addEventListener('click', () => { BSHOW += 100; bld(); });
  bld(); });
</script></body></html>
'''


def main():
    engine = (ROOT / "scripts" / "rentbuy_engine.js").read_text().replace("if (typeof module !== 'undefined') module.exports = {sdlt, pmt, nbGap, paths, simulate, solveGh, solveRent, windows};", "")
    html = HEAD + EXTRA_CSS + BODY.replace("/*ENGINE*/", engine)
    (ROOT / "web" / "data" / "rentbuy.html").write_text(html)
    print("rentbuy.html written", len(html))


if __name__ == "__main__":
    main()

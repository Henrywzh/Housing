// Buy-versus-rent engine. Monthly, nominal pounds. No DOM: the page and the node test both load this file.
// Everything the buyer and the renter would spend differently is netted into one invested account `D`
// (the buyer's, positive when the buyer is the one with spare cash), so the answer is one number:
//   diff = buyer's net worth at the end - renter's net worth at the end.
// Positive = buying ended better off.
const SDLT_BANDS = [[125000, 0.00], [250000, 0.02], [925000, 0.05], [1500000, 0.10], [1e12, 0.12]];
function sdlt(P, o) {
  let tax = 0, prev = 0;
  if (o.ftb && P <= 500000) tax = Math.max(0, P - 300000) * 0.05;           // first-time-buyer relief: nil to 300k, 5% to 500k, none above 500k
  else for (const [top, rate] of SDLT_BANDS) { if (P > prev) tax += (Math.min(P, top) - prev) * rate; prev = top; }
  if (o.addl) tax += P * 0.05;                                               // another residential property owned (anywhere in the world)
  if (o.nonres) tax += P * 0.02;                                             // not UK-resident for tax at purchase
  return tax;
}
const pmt = (L, rYear, n) => { const i = rYear / 1200; return n <= 0 ? L : (i === 0 ? L / n : L * i / (1 - Math.pow(1 + i, -n))); };
// what a new build gives up against a second-hand flat at its first resale, by years held (percent, negative); from Price Paid
function nbGap(tbl, yrs) {
  if (!tbl || !tbl.length) return 0;
  if (yrs <= tbl[0].years) return tbl[0].gap;
  for (let k = 1; k < tbl.length; k++) if (yrs <= tbl[k].years) { const a = tbl[k - 1], b = tbl[k], w = (yrs - a.years) / (b.years - a.years); return a.gap + w * (b.gap - a.gap); }
  return tbl[tbl.length - 1].gap;
}
function paths(M, gh, gr) {            // deterministic: price compounds monthly, rent steps up once a year (as a tenancy renewal would)
  const pp = [1], rp = [1];
  for (let m = 1; m <= M; m++) { pp.push(Math.pow(1 + gh / 100, m / 12)); rp.push(Math.pow(1 + gr / 100, Math.floor((m - 1) / 12))); }
  return {pp, rp};
}
function simulate(x, path) {
  const N = x.N, H = Math.max(x.H || x.N, x.N), M = Math.round(H * 12), M1 = Math.round(N * 12);
  const {pp, rp} = path || paths(M, x.gh, x.gr);
  const P = x.P, dep = P * x.dep / 100, L0 = P - dep, iF = x.rf / 1200;
  const buyCosts = sdlt(P, x) + x.legal + x.survey + x.broker + x.fee - (x.incentive || 0);
  const I0 = dep + buyCosts - x.rent0 * 12 * 5 / 52;             // cash the renter keeps instead (less the tenancy deposit, which comes back)
  let bal = L0, pay = pmt(L0, x.rFix, x.term * 12), D = 0, Rdep = x.rent0 * 12 * 5 / 52;
  const T = {rent: 0, moves: 0, interest: 0, running: 0, tax: 0, rentIn: 0};
  const fixM = Math.round(x.fix * 12);
  let lastR = x.rFix;
  for (let m = 1; m <= M; m++) {
    // the rate: the fix, then the follow-on rate; once let out, the buy-to-let rate if one is given (the lender must consent to letting)
    let r = m <= fixM ? x.rFix : x.rAfter;
    if (m > M1 && x.rLet != null) r = x.rLet;
    if (r !== lastR) { pay = pmt(bal, r, x.term * 12 - (m - 1)); lastR = r; }
    const interest = bal * r / 1200; let princ = pay - interest; if (princ > bal) princ = bal;
    bal -= princ; const payM = interest + princ; T.interest += interest;
    const V = x.P * pp[m], sc = x.sc0 * Math.pow(1 + x.scg / 100, Math.floor((m - 1) / 12)) / 12;
    const run = sc + x.groundRent / 12 + x.maint / 100 * V / 12;
    const mrent = x.rent0 * rp[m];
    T.running += run;
    let cf;
    if (m <= M1) {                                                // living in it: the renter would have paid rent (+ the odd move)
      let rn = mrent; T.rent += mrent;
      if (x.moveEvery > 0 && m > 1 && (m - 1) % Math.round(x.moveEvery * 12) === 0 && m <= M1) { rn += x.moveCost; T.moves += x.moveCost; }
      cf = rn - (payM + run);
    } else {                                                      // let out after you leave
      const inc = mrent * (1 - x.void / 100) * (1 - x.mgmt / 100); T.rentIn += inc;
      const tax = Math.max(0, x.tInc / 100 * (inc - run) - 0.20 * interest);   // Section 24: finance costs only get a 20% credit
      T.tax += tax;
      cf = inc - (payM + run) - tax;
    }
    D = D * (1 + iF) + cf;
  }
  const Vexit0 = x.P * pp[M];
  const gap = x.type === 'new' ? nbGap(x.nb, H) / 100 * (x.nbMult == null ? 1 : x.nbMult) : 0;
  const Vexit = Vexit0 * (1 + gap);
  const sellCosts = Vexit * x.agent / 100 + x.sellLegal;
  const remFix = Math.max(0, fixM - M), erc = remFix > 0 ? bal * x.erc / 100 * Math.ceil(remFix / 12) : 0;
  let cgt = 0;
  if (H > N) {                                                    // main-home relief covers the years you lived there plus the last 9 months
    const basis = P + sdlt(P, x) + x.legal, gain = Vexit - sellCosts - basis;
    const frac = Math.max(0, M - (M1 + 9)) / M;
    cgt = Math.max(0, gain * frac - 3000) * x.cgt / 100;
  }
  const buyNW = Vexit - sellCosts - erc - cgt - bal + D;
  const rentNW = I0 * Math.pow(1 + iF, M) + Rdep * 0;             // deposit is returned at the same nominal value, tracked in I0 net above
  // the deposit comes back at the end of the tenancy: add it back at face value
  const rentNWfinal = rentNW + Rdep;
  const diff = buyNW - rentNWfinal;
  const priceGain = Vexit - P;
  const costs = {rent: T.rent + T.moves, interest: T.interest, running: T.running, buy: buyCosts, sell: sellCosts + erc + cgt, price: priceGain, tax: T.tax, rentIn: T.rentIn};
  const opp = diff - ((T.rent + T.moves) - (T.interest + T.running + buyCosts + sellCosts + erc + cgt - priceGain) + (T.rentIn - T.tax));
  return {diff, buyNW, rentNW: rentNWfinal, Vexit, bal, sellCosts, erc, cgt, buyCosts, sdlt: sdlt(P, x), pay1: pmt(L0, x.rFix, x.term * 12), L0, I0, costs, opp, M};
}
function solveGh(x, lo = -15, hi = 20) {                        // price growth (%/yr) at which buying and renting end level
  const f = g => simulate({...x, gh: g}).diff;
  if (f(lo) > 0) return null; if (f(hi) < 0) return null;
  for (let k = 0; k < 60; k++) { const mid = (lo + hi) / 2; f(mid) > 0 ? (hi = mid) : (lo = mid); }
  return (lo + hi) / 2;
}
function solveRent(x, lo = 200, hi = 20000) {                    // monthly rent at which the two end level
  const f = r => simulate({...x, rent0: r}).diff;
  if (f(lo) > 0) return null; if (f(hi) < 0) return null;           // diff rises with rent: buying wins at or above the answer
  for (let k = 0; k < 60; k++) { const mid = (lo + hi) / 2; f(mid) > 0 ? (hi = mid) : (lo = mid); }
  return (lo + hi) / 2;
}
// every historical start: London flat prices as they actually moved; rents as they actually moved where the index exists (2005 on), else the assumption
function windows(x, flat, flatFrom, rent, rentFrom) {
  const M = Math.round(Math.max(x.H || x.N, x.N) * 12), out = [];
  const ym = (s, k) => { const [y, m] = s.split('-').map(Number), t = y * 12 + m - 1 + k; return Math.floor(t / 12) + '-' + String(t % 12 + 1).padStart(2, '0'); };
  const off = (a, b) => { const [y1, m1] = a.split('-').map(Number), [y2, m2] = b.split('-').map(Number); return (y2 * 12 + m2) - (y1 * 12 + m1); };
  const ro = off(flatFrom, rentFrom);
  for (let s = 0; s + M < flat.length; s++) {
    const pp = [], rp = [], useRent = s >= ro && (s - ro + M) < rent.length;
    for (let m = 0; m <= M; m++) { pp.push(flat[s + m] / flat[s]); rp.push(useRent ? rent[s - ro + m] / rent[s - ro] : Math.pow(1 + x.gr / 100, Math.floor(Math.max(m - 1, 0) / 12))); }
    out.push({start: ym(flatFrom, s), diff: simulate(x, {pp, rp}).diff, realRent: useRent, gh: (Math.pow(pp[M], 12 / M) - 1) * 100});
  }
  return out;
}
if (typeof module !== 'undefined') module.exports = {sdlt, pmt, nbGap, paths, simulate, solveGh, solveRent, windows};

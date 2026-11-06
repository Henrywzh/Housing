# 新楼 studio / 1-bed 租金（≤ £1,900 pcm）— 2026-11-01

来源：Rightmove 公开搜索，全伦敦 to-rent，studio 与 1-bed，£0–1,900，全分页抓完
（studio 1,836 条、1-bed 3,513 条，计数与去重后一致）。逐条明细见
`rent_new_builds_20261101.csv`。

口径与限制
- 只看到 ≤ £1,900 的广告；更贵的同楼房源不在内，所以"套数"不是该楼全部在租量。
- 同一套可能被多家中介重复挂出；WEM Tower 一组广告 available 日期在 2025 年但
  2026-10 底重新发布，需向中介确认是否真空置。
- 楼盘匹配：地址文字命中且距楼盘中心 ≤ 600 m，或坐标距离 ≤ 150 m。"West Gate,
  Ealing" 未写楼名的条目按位置归入 Westgate House，未逐条核实。
- 地图的楼盘库（`projects.json`）来自 Price Paid 新房**出售**记录，纯 build-to-rent
  楼（整栋出租、无个人买卖）不在里面，例如 330 Ealing Road。

## 你点名的楼

| 楼盘 | 开发 / 类型 | ≤£1,900 广告 | studio 最低 | 1-bed 最低 | ≤£1,700 条数 |
|---|---|---|---|---|---|
| WEM Tower, HA9（Stonebridge Park，Z3）| Home Made；HomeViews 3.64 | 11 | £1,500 | £1,500 | 9 |
| Daimler House / 330 Ealing Road（Alperton Yard，HA0 4LL）| Telford Homes BTR，运营 ila，461 套，2026 竣工 | 5 | £1,625 | £1,840 | 4 |
| Westgate House, W5（Hanger Lane，Z3）| Galliard；HomeViews 3.73 | 17（多为 studio）| £1,450 | £1,450 | 15 |
| Brent Way / The Brentford Project, TW8 | Ballymore | 2 | £1,795 | — | 0 |
| Grand Union, HA0（Berkeley）| Berkeley，2022 起 | 9 | £1,600 | £1,700 | 4 |
| 243 Ealing Road（Grand Union House，Hill）| Hill Group；HomeViews 2.73 | 0 | — | — | — |

## 其他 ≥100 套、≤£1,700 房源多的新楼（按地图楼盘库匹配，≤80 m）

| 楼盘 | 开发 | 车站 / 区 | 到 Green Park | 广告数（≤£1,700）| 1-bed 中位 |
|---|---|---|---|---|---|
| Trinity Square | Galliard | Hounslow Central Z4 | 49 min | 18 (18) | £1,500 |
| Saffron Square | Berkeley | West Croydon Z5 | 41 min | 12 (12) | £1,500 |
| Greenleaf Walk | — | Southall Z4 | 38 min | 14 (13) | £1,700 |
| Hayes Village | Barratt | Hayes & Harlington Z5 | 40 min | 7 (5) | £1,700 |
| Central House | Galliard | Hounslow Central Z4 | 47 min | 6 (5) | £1,590 |
| Riverdale House | Galliard | Lewisham Z2/3 | 34 min | 5 (4) | £1,700 |
| Yardmaster House | Peabody | East Croydon Z5 | 38 min | 4 (4) | £1,650 |
| Wembley Parade | Anthology | Wembley Park Z4 | 30 min | 2 (2) | studio £1,550 |
| The Hub | JLL | Harrow-on-the-Hill Z5 | 32 min | 12 (3) | £1,800 |

不在地图库里、带新楼 / BTR 信号（Rightmove 的 development 标记或 concierge、gym、
roof terrace、build to rent 等字样）的成团房源：The Rex（Kingston，£1,400–1,585）、
Altura（Croydon）、Folk at The Palm House 与 Lowlands Road 几栋（Harrow，£1,300–1,400）、
Aquifer House（Ilford，£1,750–1,810）、Barking Wharf Square、Momento Hayes、
Merevale House（Wembley Park，£1,695–1,775）、The Wiltern（Perivale）、The Apiary（Ealing）。
Heathrow House（TW5）等是办公楼改建，Purley Way 一组 £1,000 左右，需逐个核实。

## Build-to-rent（整栋出租）≤ £1,900 —— 按运营方识别

识别方法：Rightmove 广告的分店名是 BTR 运营方本身（Greystar、ila、Vonder、Home Made、
Simple Life、Fizzy、Grainger、UNCLE、DANDI、Quarters、Node 等）。通勤为地图的
Green Park 08:40 到达网格中最近点，网格点可能离楼几百米，只作粗估。
`btr.json`（scratchpad）里有逐楼明细。

排除 / 警示
- **DMR（折扣市场租金）有收入上限**：Greenford Quay 的 £1,455 studio 和 £1,815 1-bed
  写明家庭收入须在 £57,935–90,000 之间，按你的 £115k 不符合；同楼 £1,850/1,865 是市场价。
  L&Q、Hayes Village 的 L&Q 单位同理。
- **Co-living / 微型 studio**（< 300 sq ft）：DANDI Willesden / Harrow / Wembley、UNCLE
  Stockwell、Quarters（Kilburn / Croydon / Swiss Cottage）、Enclave Acton、Node、
  Holm Wimbledon Park、The Rex、Folk、Gravity Co、Altura 的小 studio。便宜但不是完整公寓。
- Hello Neighbour 是分散单套出租，不是成栋 BTR，未计入。

完整公寓、≤ £1,900 的 BTR（按通勤排序）

| 楼 | 运营方 | 区域 | 通勤≈ | studio | 1-bed | 备注 |
|---|---|---|---|---|---|---|
| Merevale House（Vonder Wembley） | Vonder | Wembley Park | 26 min | £1,695–1,775（411–441 sq ft）| £1,895 | 免押金选项 |
| Mitre Yard | ila | Scrubs Lane NW10 | 26 min | £1,887（421 sq ft）| — | |
| Beton | Home Made | Wembley Park | 27 min | £1,800–1,900 | — | |
| The Apiary | VervLife | Ealing Broadway | 27 min | £1,600–1,645 | — | 含账单 |
| Ashbee, Brent Cross Town | 经 Settio | Brent Cross | 29 min | £1,650（474 sq ft）| — | |
| Bradstowe House | Vonder | Harrow | 30 min | — | £1,695–1,765（497–620 sq ft）| 免押金选项 |
| UNCLE Southall | UNCLE | Southall | 30 min | — | £1,850（592 sq ft）| |
| The Gardens | Grainger | East Dulwich | 33 min | £1,465（367）| £1,540（382，偏小）| |
| WEM Tower | Home Made | Stonebridge Park | 34 min | £1,500–1,750 | £1,500–1,750 | 写明 bills included*，需问清 |
| Momento Hayes | Greystar | Hayes & Harlington | 35 min | £1,660（474）| £1,782–1,816（538）| |
| Machine Works House | ila | Hayes | 35 min | — | £1,680–1,700（565）| |
| Material Store House | Fizzy | Hayes | 35 min | — | £1,730–1,885（531）| |
| Ten Degrees / The Blossoms | Greystar | East Croydon | 35 min | — | £1,779–1,830（412–594）| |
| Momento Barking | Greystar | Barking Wharf | 36 min | £1,425–1,505（387–395）| £1,645–1,695（530）| 河边 |
| Daimler House（Alperton Yard） | ila | Alperton | 36 min | £1,625–1,655（425）| £1,840（569）| 2026 新楼 |
| Fresh Wharf | Simple Life (L&Q) | Barking | 36 min | — | £1,650–1,740 | 河边 |
| Cambium House | Wembley Park Residential | Wembley Park | 37 min | £1,700（498）| £1,750–1,850（520）| |
| Aquifer House | ila | Ilford | 37 min | — | £1,750–1,900（~585）| |
| Beam Park | Simple Life | Rainham | 41 min | — | £1,480–1,610 | |
| Vonder Skies / Village | Vonder | Brentford | 45–48 min | £1,450–1,525 | £1,675–1,750（453–538）| 带家具 |

## 和 Ballymore Brentford Project 类似的（水边、镇中心、商住混合、新近完工）

Brentford Project 本身：≤ £1,900 只有 2 套 studio（Hollandbury House £1,795、另一套
£1,850），没有 ≤ £1,900 的 1-bed。

| 楼盘 | 开发 | 特征 | 通勤≈ | ≤ £1,900 价格 |
|---|---|---|---|---|
| Royal Wharf | Ballymore | 泰晤士河边，自带商业街 | 27–28 min | studio £1,750–1,850（387 sq ft）|
| Greenwich Peninsula | Knight Dragon | 河边，大型规划新区 | 24 min | studio £1,645 |
| Grand Union | Berkeley | 运河边，公园，商住混合 | ~45 min | studio £1,600–1,690；1-bed £1,700–1,800 |
| Kew Bridge | St George | 河边，紧邻 Brentford | 36 min | 1-bed £1,700–1,850 |
| Royal Arsenal Riverside | Berkeley | 河边，老兵工厂改造 | 35–40 min | studio £1,700；1-bed £1,725 |
| Brentford Lock West | — | 运河边，Brentford | 45 min | 1-bed £1,750 |
| Greenford Quay（BTR）| Greystar | 运河边，整片新区 | 41 min | 市场价 1-bed £1,850–1,865 |
| Momento Barking / Fresh Wharf（BTR）| Greystar / L&Q | Roding 河边，新区 | 36 min | 1-bed £1,645–1,740 |

## 放宽到 ≥ 25 m²（269 sq ft）后多出来的（只有约 29% 广告写了面积）

| 楼 | 面积 | 价格 | 通勤≈ | 性质 |
|---|---|---|---|---|
| The Quarters Swiss Cottage | 29 m² | studio £1,890 | 14 min | 小 studio 公寓 |
| DANDI Willesden Lane | 26 m² | studio £1,781 | 21 min | 小 studio |
| DANDI The Heights / Apex House（Harrow）| 28 m² | studio £1,393–1,438 | 30 min | 小 studio |
| Altura（Croydon）| 26–28 m² | studio £1,257–1,657 | 35 min | 广告写 8 周免租 |
| The Quarters Croydon | 28 m² | studio £1,180 | 35 min | 小 studio |
| Folk House / The Palm House（Harrow）| 25 m² | studio £1,361–1,574 | 34 min | co-living |
| Gravity Co Hounslow | 27 m² | studio £1,545 | 44 min | co-living |
| DANDI Haydon Way（Wandsworth）| 25 m² | studio £1,750 | 28 min | 小 studio |

## TfL 早晚高峰往返 Green Park（2026-03-01 起，PAYG，第三方汇总，未核对 TfL 官方表）

晚高峰 16:00–19:00 从 Zone 1 出发同样收 peak。每天 2 程都低于日封顶，所以按单程计；
每月按 5 天 × 52 / 12 ≈ 21.7 个工作日。

| 区间 | peak 单程 | 每天 | 每月≈ | 日封顶 / 周封顶 |
|---|---|---|---|---|
| Zone 1–3 | £3.90 | £7.80 | £169 | £10.50 / £52.50 |
| Zone 1–4 | £4.80 | £9.60 | £208 | £12.80 / £64.20 |
| Zone 1–5 | £5.30 | £10.60 | £230 | £15.30 / £76.40 |

## Grand Union vs Alperton Yard vs WEM Tower

| | Grand Union（Berkeley）| Alperton Yard / Daimler House（ila）| WEM Tower（Home Made）|
|---|---|---|---|
| 类型 | 出售盘，个人房东出租 | 整栋 BTR，2026 竣工 | 整栋 BTR，2019 起 |
| 车站 / 区 | Stonebridge Park Z3（约 700 m）；Alperton Z4 | Alperton Z4（约 2 分钟）| Stonebridge Park Z3（约 30 秒）|
| 到 Green Park | ~42–45 min，Bakerloo 换 Jubilee | ~36 min，Piccadilly 直达不换乘 | ~34–36 min，Bakerloo 换 Jubilee |
| 每月车费≈ | £169 | £208 | £169 |
| studio | £1,600–1,690（427–431 sq ft）| £1,625–1,655（425–500 sq ft）| £1,500–1,750（未写面积）|
| 1-bed | £1,700–1,900（418–560 sq ft）| £1,840（569 sq ft）| £1,500–1,750 |
| 租金 + 车费（studio 起）| ≈ £1,769 | ≈ £1,833 | ≈ £1,669 |
| 租金 + 车费（1-bed 起）| ≈ £1,869 | ≈ £2,048 | ≈ £1,669 |
| HomeViews | 无评分 | 无（新楼）| 3.64（37 条）|
| 其他 | 运河、公园；房东各不相同 | 免押金选项、全新 | 广告写含账单*、空调、24 h 礼宾、健身房；紧邻 North Circular |

## 怎么找类似的新 / 再开发区

1. 地图楼盘库按车站汇总：Zone 3–5、通勤 ≤ 45 分钟、较新楼盘最多的车站——Canning Town、
   Colindale、Hayes & Harlington、Harrow-on-the-Hill、Southall、Hanwell、Barking、
   Harrow & Wealdstone、Wembley Park、Tottenham Hale、Wood Green、Kidbrooke、Brent Cross。
   这个库只来自出售记录，Alperton 这类 BTR 为主的地方会被低估。
2. 规划层面：GLA 的 Opportunity Areas 与 Housing Zones、各区 Local Plan 的 growth area
   （Alperton 是 Brent 的 growth area；同类还有 Old Oak & Park Royal、Brent Cross、
   Wembley、Southall、Meridian Water、Barking Riverside）。
3. 在建 / 刚完工：Planning London Datahub（伦敦开发数据库）按完工年份和套数筛。
4. BTR 运营方的楼盘列表：Greystar、ila、Vonder、Get Living、Quintain（Tipi）、Grainger、
   Fizzy、Simple Life、Home Made，它们的新楼往往成片出现在上述再开发区。
5. 共同特征：运河 / 河边的旧工业地块、离地铁或 Elizabeth line 步行 10 分钟内、
   近 5 年 Rightmove 上带 "development" 标记的房源扎堆。

## 两人住 4–5 年：推荐区域（2026-11-03）

方法：地图楼盘库里 ≥100 套、2016 年后首售的楼盘，加上整栋 BTR；安全 = 楼盘 400 m 内
LSOA 的"居民相关"犯罪率（警方数据 36 个月，`lsoa_safety.csv`），pct_rank 1.0 = 全伦敦最差，
全伦敦中位约 84 起 / 千人 / 年；房源 = 今天 ≤ £1,900、500 m 内的 Rightmove 广告。
体育场、商业中心、车站所在的 LSOA 会被人流拉高（Wembley Park、Croydon、Stratford），
单个 LSOA 样本小，只作排序参考。

第一档：安全排名前一半、新、通勤 ≤ 37 分钟、有 1-bed ≤ £1,900

| 区域 / 楼盘 | 车站 / 区 | 到 Green Park | 安全 rank | 1-bed 中位（条数）| 备注 |
|---|---|---|---|---|---|
| Greenwich Peninsula（The Lighterman 等）| North Greenwich Z2/3 | ~32 min，Jubilee 直达 | 0.43 | £1,595（6）| HomeViews 4.35，河边 |
| Stanmore Place（St Edward）| Canons Park Z5 | ~38 min，Jubilee 直达 | 0.17 | £1,675（8）| 最安全；Z5 车费约 £230 / 月 |
| Acton：Southsea Heights / Silverleaf House | Acton Town Z3 / Acton Main Line Z3 | 26–29 min（Piccadilly 直达 / Elizabeth line）| 0.46–0.51 | £1,650–1,800 | Silverleaf 2024 年新楼 |
| Surrey Quays / Canada Water（Marine Wharf East）| Surrey Quays Z2 | ~29 min | 0.50 | £1,680（3）| HomeViews 4.3 |
| Colindale（Colindale Gardens、Beaufort Park）| Colindale Z4 | 33–40 min，Northern 换乘 | 0.53–0.55 | £1,650–1,750（13–17）| 房源最多，大型社区 |
| WEM Tower | Stonebridge Park Z3 | ~35 min | 0.52 | £1,600（7）| BTR，含账单* |

备选：Royal Wharf（Ballymore，rank 0.27，约 32 分钟，但 ≤ £1,900 只有 studio）；
Greenford Quay（0.31，但约 41 分钟，市场价 1-bed £1,850+）。

中间档（rank 0.7 左右）：Alperton Yard 0.73、Westgate House 0.73、North Acton 0.70、
Hendon Waterside 0.71。Grand Union 所在的 LSOA（Brent 026D）为 0.83，和工业区同一片，偏高。

建议避开或实地夜间看过再定（rank ≥ 0.85）：Hayes 一片（0.88–0.91）、Croydon 中心（0.88–0.98）、
Barking 河边（0.93–0.96）、Southall（0.96）、Wembley Park 体育场一侧（0.86–0.95）、
London City Island（0.94）。

## Stanmore Place 楼龄（Price Paid 首次新房成交，作竣工代理）

| 楼 | 街道 | 首售 |
|---|---|---|
| Regency / Sovereign / Victoria Court | Unwin Way | 2010-10 – 2011 |
| Henry Court | Unwin Way | 2011-05 – 2013 |
| Madeleine Court | Letchworth Road | 2012-05 – 2013 |
| Attlee Court | Unwin Way | 2013-04 |
| Clement Court、Arthur Court | Letchworth Road | 2015 |
| Dukes Court、Carnarvon Court、Royal Court | Howard Road | 2016-04 – 2017 |

今天 ≤ £1,900 的 Stanmore Place 1-bed 都在 Unwin Way / Letchworth Road，约 2011–2015 年。

## 只看 2021 年后首售的楼盘：今天的具体房源（以 Grand Union 为基准）

| 楼盘 | 首售 | 车站 / 通勤 | 安全 rank | 房源 |
|---|---|---|---|---|
| Grand Union（Berkeley）| 2022-03 | Stonebridge Park Z3，~42 min | 0.83 | studio £1,600（427 sq ft）、£1,690（431）；1-bed £1,700（418）、£1,750、£1,850、£1,900（560）|
| Silkstream（Berkeley，Berkeley Living 直租）| 2024-11 | Hendon，~35 min | 0.69 | 1-bed £1,900（551 sq ft），首月免租 |
| Colindale Gardens · Florence House（BTR）| 新 | Colindale Z4，~33 min | ~0.55 | studio £1,750（431）；1-bed £1,900（594）|
| Delfino House, Colindale（BTR）| 新 | Colindale Z4 | ~0.55 | studio £1,767–1,770（450），4 周免租 |
| Dara House / Capitol Way, Colindale | 2021-04 | Colindale Z4，~41 min | 0.61 | 1-bed £1,700、£1,770（506）、£1,850（547）|
| Alperton Yard / Daimler House（ila BTR）| 2026 | Alperton Z4，~36 min 直达 | 0.73 | studio £1,625（425–500）、£1,655；1-bed £1,840（569）|
| Westgate House（Galliard）| 2021-04 | Hanger Lane Z3，~35 min | 0.73 | 1-bed £1,450、£1,700；studio £1,500–1,625（366–495）|
| Canning Town（Galliard）| 2023-03 | Royal Victoria Z3，~30 min | 0.75 | studio £1,700（463）；1-bed £1,750（501）|
| Caspian Wharf（Berkeley）| 2022-10 | Devons Road Z2，~44 min | 0.56 | studio £1,500、£1,500、£1,600、£1,650 |
| The Verdean, Acton | 2024-03 | Acton Main Line Z3，~26 min | 0.51 | studio £1,850 |
| South Quay（Bellway）| 2022-07 | Crossharbour Z2，~28 min | 0.67 | 1-bed £1,900 |
| Dock28, Thamesmead | 2023-11 | ~44 min | 0.44 | 1-bed £1,750、£1,800 |

## 2026-11-03 更正与补充

- 用户判断：安全分（LSOA 犯罪率）不准，以上各表的 "安全 rank" 列不作依据；Galliard 的
  Canning Town 楼盘排除（用户指出楼有安全问题）。
- Stanmore Place 房源 https://www.rightmove.co.uk/properties/95050812：£1,595 pcm，带家具，
  2026-11-13 可入住，council tax C，邮编 HA7 1FG = Henry Court, Unwin Way，Price Paid 首售
  2011-05 – 2013-06，约 2011–2013 年建成。
- Alperton Yard（330 Ealing Road / Alperton Depot）是 3 栋相连楼，共 461 套：Block A、B 为
  306 套 BTR（Daimler House 属其中），Block C 为 98 套 London Affordable Rent + 57 套共有产权。
- Alperton 一带其他新楼：
  - Grand Union（Berkeley，2022 起），见前表。
  - Westgate House（Galliard，2021，Hanger Lane）——同为 Galliard，用户可自行决定是否排除。
  - The Assembly, 2 Station Grove HA0 4AH（Wembley Central 旁，BTR，186 套，Savills 管理，
    已在出租）：1-bed £1,800–1,850（538 sq ft，7 楼，EPC B），广告有 2 周免租。
  - Alperton Waterside（Redrow + Peabody，Bridgewater Road / 346 Ealing Road，23 层，
    327 套私人房含部分 BTR）——2019 年获批，完工状态未核实。
  - Atlip Gardens（2 Atlip Road，规划 464 套含 co-living，目标约 2028）、245–253 Ealing Road
    （已批）——尚未建成。
  - Bridgewater Road 上 £1,450–1,500 的 1-bed 是旧楼，不是新楼。

## 四个候选的每月总成本：租金 + council tax + 车费（2026/27）

Council tax（含 GLA，官方表）：Harrow C £2,232.06 / 年；Brent B £1,738.54、C £1,986.91 / 年。
太太是全日制学生 → 她不计人头，只剩你一个成人 → 单人 25% 折扣（需交学校出具的证明）。
车费只算你一个人，早晚高峰往返 Green Park，按 21.7 个工作日。
等级来自 Rightmove 广告：Stanmore Place C、Perceval Square C、Grand Union（Beresford Ave、
Allium House）C、Alperton Yard studio B；Alperton Yard 1-bed 和 Grand Union 560 sq ft 那套
广告未写，按 C 计。

| 房源 | 楼龄 | 租金 | council tax 全额 / 学生折扣 | 车费（区）| 合计：两人都非学生 | 合计：太太学生 |
|---|---|---|---|---|---|---|
| Stanmore Place 1-bed（Henry Court，95050812）| 2011–13 | £1,595 | £186 / £140 | £230（Z5）| **£2,011** | **£1,965** |
| Bryant Apartments, Harrow 1-bed（94881654）| 2018 | £1,800 | £186 / £140 | £230（Z5）| £2,216 | £2,170 |
| Grand Union 1-bed 418 sq ft（92631831）| 2022+ | £1,700 | £166 / £124 | £169（Z3）| **£2,035** | **£1,993** |
| Grand Union 1-bed 560 sq ft（94492641）| 2022+ | £1,900 | £166 / £124 | £169（Z3）| £2,235 | £2,193 |
| Alperton Yard studio 500 sq ft（94955577）| 2026 | £1,625 | £145 / £109 | £208（Z4）| £1,978 | £1,942 |
| Alperton Yard 1-bed 569 sq ft（94939155）| 2026 | £1,840 | £166 / £124 | £208（Z4）| £2,214 | £2,172 |

## 加上 bills（估算，2026-11）

EPC 登记（政府 EPC API）显示三处都是**楼宇集中供热 / heat network**（"Community scheme"），
不是户内燃气锅炉——Stanmore 广告写的 "gas central heating" 实为小区燃气集中供热。
heat network 不受 Ofgem 价格上限约束，各运营方自定单价和日常费，是最大不确定项。

EPC 记录的面积：Henry Court 1-bed 38–56 m²（多为 42 / 47 m²，EPC C）；Alperton Yard
（Daimler House, HA0 4GS）39 / 50 / 52 m²，EPC B（84–85）；Grand Union Waterview House
40 / 51 / 54 m²，EPC B（84–85）。同一 SAP 价格下 EPC 模型的采暖费 Henry Court 约
£170–195 / 年，比 Alperton Yard（£138–147）和 Grand Union（£151–178）高 20–30%（楼更老）。

假设（两人、无电暖，每月）：
- 采暖 + 热水（heat network）：年用热 3,500–4,500 kWh，单价 12–20p，日常费 £0.5–1 / 天
  → £50–105；Stanmore 按 +25% 取 £65–120。中值：Stanmore £90、Alperton £75、Grand Union £78。
- 电：约 2,000 kWh / 年 × 26.32p（2026-10 至 12 月价格上限全国均价）+ 伦敦日常费约 £267 / 年
  ≈ £66；studio 取 £60。
- 水：Brent 为 Thames Water（供水 + 污水），两人计量约 £637 / 年 ≈ £53；Stanmore 为
  Affinity Water 供水（约 £266 / 年）+ Thames 污水，估 ≈ £47。
- 宽带约 £28；TV licence £180 / 年 ≈ £15（看直播或 iPlayer 才需要）。

| | 租金 + council tax + 车费（都非学生 / 太太学生）| bills 估算 | **总计（都非学生 / 太太学生）**|
|---|---|---|---|
| Stanmore Place 1-bed £1,595 | £2,011 / £1,965 | ≈ £245（£215–275）| **≈ £2,256 / £2,210** |
| Alperton Yard studio 500 sq ft £1,625 | £1,978 / £1,942 | ≈ £231（£205–265）| **≈ £2,209 / £2,173** |
| Grand Union 1-bed 418 sq ft £1,700 | £2,035 / £1,993 | ≈ £239（£210–275）| **≈ £2,274 / £2,232** |

修订（不看电视、便宜宽带、用电按两人小户型 1,600 kWh / 年）：TV licence 去掉；宽带按 £12–15
（Hyperoptic 150Mb £12 / 12 个月、Community Fibre £14–15 / 24 个月，需按地址确认能否安装）；
电 ≈ £57（studio ≈ £52）。bills 约：Stanmore £208、Alperton Yard studio £194、Grand Union £202。
总计（都非学生 / 太太学生）：Stanmore ≈ £2,219 / £2,173；Alperton Yard ≈ £2,172 / £2,136；
Grand Union ≈ £2,237 / £2,195。

## Hayes & Harlington / Southall：£1,500–1,700 的较新楼房源（2026-11-04）

楼龄 = Price Paid 首次新房成交或 EPC 首次登记（政府 EPC API）。Council tax 2026/27：
Hillingdon B £1,591、C £1,818 / 年（第三方汇总）；Ealing B £1,663、C £1,901 / 年（官方）。
车费：Hayes & Harlington Z5 ≈ £230 / 月，Southall Z4 ≈ £208 / 月（Elizabeth line）。

Hayes（2018 年后）
| 楼 | 建成 | 房源 |
|---|---|---|
| Arusha Court, Hayes Village（Barratt）| 2025 | 1-bed £1,700（450 sq ft，94951011）、£1,700（92783424）|
| Robusta / Caturra / Excelsa Court, Hayes Village | 2025 | 1-bed £1,650（94228434，C）、£1,550（399 sq ft，88746294）；studio £1,550（94341957，B）|
| Forastero House, Hayes Village | 2023 | 1-bed £1,600（94838628，C）、£1,600（423 sq ft，94028856）、£1,650（94487949）|
| Mortise House, Newhayes（Fairview）| 2023 | 1-bed £1,650（94348728，C）|
| Momento Hayes 新楼（Greystar BTR，UB3 1EE）| 2025 | studio £1,660（474 sq ft，94975572，B）|
| Machine Works House（ila BTR）| 未核实 | 1-bed £1,680（565）、£1,700（568）|
| The Stylus, Stylus Place（RCAM BTR）| 2019 | 1-bed £1,575、£1,600、£1,690、£1,700（C）|
| Boiler House / Material Walk（Old Vinyl Factory）| 2018 | 1-bed £1,600（576 sq ft，94364550，C）、£1,700（565，94898784，C）|

Southall（The Green Quarter，Berkeley；The West Works）
| 楼 | 建成 | 房源 |
|---|---|---|
| Iris House | 2023 | 1-bed £1,700（165586565）|
| Watson House（UB1 1FQ）| 2021 | 1-bed £1,650（566 sq ft，93576528，B）、£1,650（440，94421451，B）；studio £1,600（431，91291719，B）|
| Sibley House（UB1 1FP）| 2021 | 1-bed £1,700（565 sq ft，94641813）、£1,700（94305330，B）；studio £1,550–1,600（442 sq ft，B）|
| Arber House（UB1 1FR）| 2021 | 1-bed £1,500（409 sq ft，94197276）、£1,600（94977564，B）；studio £1,550（420，B）、£1,600 |
| Edwin House（UB1 1FS）| 2020-12 | 1-bed £1,650（94838199，B）；studio £1,550 |
| Ashwell / Samuelson House（The West Works）| 2020–21 | 1-bed £1,600（C）、£1,550、£1,625 |

每月（租金 + council tax + bills ≈ £200，不含车费；都非学生 / 太太学生）
- Southall Watson House 1-bed 566 sq ft £1,650（Ealing B）：≈ £1,989 / £1,954，另加车费 £208
- Southall Arber House 1-bed £1,600（B）：≈ £1,939 / £1,904，另加 £208
- Hayes Forastero House 1-bed £1,600（Hillingdon C）：≈ £1,952 / £1,914，另加 £230
- Hayes Boiler House 1-bed 576 sq ft £1,600（C）：≈ £1,952 / £1,914，另加 £230
- Hayes Arusha Court 1-bed £1,700（2025，按 C）：≈ £2,052 / £2,014，另加 £230

## Census 2021：楼盘 600 m 内人口构成

| | 印度裔 | 全部亚裔大类相关 | 白人 | 宗教前三 |
|---|---|---|---|---|
| Southall Green Quarter | 51% | 巴基斯坦裔 11% | 5% | 锡克 29%、基督 24%、穆斯林 22% |
| Southall West Works | 46% | 巴基斯坦裔 10% | 7% | 穆斯林 27%、基督 26%、锡克 25% |
| Hayes Village | 35% | 巴基斯坦裔 7% | 20% | 基督 28%、穆斯林 26%、锡克 16% |
| Hayes Old Vinyl Factory | 38% | 巴基斯坦裔 8% | 21% | 基督 29%、穆斯林 20%、锡克 19% |
| Alperton Yard | 56% | 巴基斯坦裔 4% | 11% | 印度教 53%、基督 19% |
| Grand Union | 54% | 巴基斯坦裔 3% | 17% | 印度教 54%、基督 23% |
| Stanmore Place | 31% | 巴基斯坦裔 3% | 32% | 基督 31%、印度教 26% |
| 全伦敦 | 7% | 巴基斯坦裔 3% | 54% | 基督 41%、无宗教 27% |

Census 2021 早于多数新楼入住（Hayes Village 2023–25、Green Quarter 后期），新楼住户构成
可能与周边不同。

## Grand Union 分期楼龄（EPC 首次登记 / Price Paid 首次新房成交）

| 楼 | EPC 首登 | 首次成交 |
|---|---|---|
| Unison House（HA0 1PR，第一期）| 2021-12 | 2022-03 |
| Affinity House（1PY）、Celeste House（1PX）| 2022-08 | 2022-09 / 2022-10 |
| Lavey House（1AG）| 2023-01 | 2023-02 |
| Allium House（1BD）| 2023-03 | 2023-05 |
| Vitality House（1QF）、Aspire Court（1QH）| 2024-02 / 2024-05 | — |
| Waterview House（1BE）| 2024-07 | 2024-11 |
| Clearwater House（1PG）| 2024-08 | — |
| Bow House（1PS）、Highbank House（1AW）| 2026-05 / 2026-09 | — |

第一期 2021 年底完工；之前写的 "2022 起" 指首次成交。

## 还没看过的区：2019 年后的新楼（2026-11-04）

数据来源：2026-11-01 抓取的 Rightmove 全伦敦 ≤£1,900 studio/1-bed 房源。楼龄按 EPC 首次登记日期估算。到 Green Park 的时间是 08:40 到达的门到门时间。

| 楼盘 | 区 / 车站 | 到 GP | 首次 EPC | 房源（11-01） |
|---|---|---|---|---|
| Wembley Park – Merevale House（Quintain BTR） | Z4 Wembley Park，Jubilee 直达 | 26 min | 2021-07 | studio 414 sq ft £1,695 |
| Greenford Quay（Greystar BTR；Tillermans 2021，Glassworks 2024） | Z4 Greenford | 41 min | 2021–24 | studio 453 sq ft £1,455；1b 551 sq ft £1,720 |
| Royal Arsenal Riverside – Judde House（Berkeley） | Z4 Woolwich，Elizabeth line | 35 min | 2018-08 | studio 449 sq ft £1,700（council tax B） |
| Barking Wharf Square（Greystar 管理） | Z4 Barking，c2c | 36 min | 2020-10 | studio 387–395 sq ft £1,425–1,505；1b 531–554 sq ft £1,645–1,695 |
| Kidbrooke Village – Pegler Square（Berkeley） | Z3 Kidbrooke | 39 min | 2020-02 | 1b 538 sq ft £1,900 |
| Lewisham – Anchor House（BTR，含宽带） | Z2/3 Lewisham | 27 min | 2023-06 | 1b 840 sq ft £1,560（面积需核实） |
| Ilford – Concert House / Picture House | Z4 Ilford，Elizabeth line | 37 min | 2019-09 | 1b 544 sq ft £1,800 |
| Hounslow – Charter Place（714–716 London Rd） | Z4 Hounslow East，Piccadilly 直达 | 43 min | 2019-10 | 1b 516 sq ft £1,643 |

排除：
- 楼太旧：Pinnacle Tower Wembley（2013）、Woolwich Building 22 / Vista（2008）、Kidbrooke Tizzard Grove（2013）、Adana Building（2008）。
- 不适合长住：ARK Wembley 和 Folk Harrow（co-living，约 300 sq ft），Peninsula Riverfront（rent-to-own）。

## Lewisham / Kidbrooke Village / Woolwich 细看（2026-11-04）

楼龄按 EPC 首次登记日期估算。2008 年是 EPC 制度开始的年份，首次登记是 2008 的楼实际更旧。Royal Arsenal 的 Building 22/36/48 是 Georgian/Victorian 军工厂旧楼改建。

月总成本按太太是学生（council tax 打 75 折）计算，构成：
- 租金
- council tax
- bills 约 £205（Anchor House 含 WiFi，按 £193 算）
- 两人车费：Z3 £310，Z4 £381

| 楼 | 楼龄 | 房源 | Council tax | 到 GP | 月总计 |
|---|---|---|---|---|---|
| Lewisham – Anchor House（Bale & Anchor BTR，urbanbubble） | 2023-09 | 1b 840 sq ft £1,560（11-09 起租） | Lewisham B £1,740.14（未核实 band） | 27 min，Southeastern→London Bridge→Jubilee | ≤ £2,172 |
| Woolwich – Judde House（Berkeley Royal Arsenal） | 2018-08 | studio 449 sq ft £1,700（11-30 起租） | Greenwich B £1,639.31 | 35 min，Elizabeth→Bond St→Jubilee | £2,389 |
| Kidbrooke – Wallace Court, 40 Tizzard Grove | 2020-09 | 1b 568 sq ft £1,850 | Greenwich C £1,873.51（假设） | 39 min，Southeastern→London Bridge→Jubilee | £2,482 |
| Kidbrooke – 10 Pegler Square | 2020-02 | 1b 538 sq ft £1,900（11-23 起租） | Greenwich C £1,873.51 | 39 min | £2,532 |

对照：Grand Union £2,336；Southall Arber £2,285。

较旧但 ≤10 年的楼：
- Lewisham：Swanton Court（2015）studio £1,425；Venice Corte（2015）studio £1,595；Riverdale House（2015）1b 603 sq ft £1,800
- Woolwich：Victory Parade（2017）studio £1,750；Brumwell Avenue（2019）1b £1,750

## Wembley Park / Wembley Central：£1,650–1,900（2026-11-01 房源，EPC 首次登记 = 楼龄）
| 楼 | 楼龄 | 房源 | 备注 |
|---|---|---|---|
| The Robinson（Quintain Tipi） | 2021-01 | studio 465 sq ft £1,724 | 广告写 16% off，band C |
| Canada Gardens（Tipi） | 无 EPC（2022–23 新楼） | studio 480 sq ft £1,800–1,836 | 广告写 12% off，band C |
| Merevale House（Tipi） | 2021-07 | studio 414 sq ft £1,695 | 11-04 已下架 |
| Cambium House | 2016-10 | studio 419 sq ft £1,700 | — |
| Ferrum / Beton / Alameda（Tipi） | 2019 | studio 450 sq ft £1,800–1,900 | — |
| New York House, 2 Stadium Way | 2021-10 | 1b 350 sq ft £1,750 | 面积小，co-living 式 |
| 3 Park Lane（Wembley Central） | 2020-03 | 1b 570 sq ft £1,900 | 有健身房、篮球场 |
| The Assembly, Station Grove | 2016-08 | 1b £1,800–1,850 | 2 周免租 |

Robinson studio 月总计（太太学生）：1,724 + Brent C £124 + bills £205 = £2,053；加两人 Z4 车费 £381 = £2,434。

## Lewisham 2015 年后的楼：studio / 1-bed 实际报价（Rightmove "Lewisham" 区域，£1,200–2,600，2026-11-04 抓取）
| 楼 | 楼龄（EPC） | 户型 | 报价 |
|---|---|---|---|
| Valton House, Mercy Terrace（Ladywell） | 2019 | studio 243 sq ft | £1,257 |
| Swanton Court | 2015 | studio | £1,425 |
| Venice Corte | 2015 | studio | £1,595 |
| Riverdale House | 2015 | 1b 603 sq ft | £1,800 |
| Anchor House（Bale & Anchor BTR） | 2023 | 1b 592 sq ft / 840 sq ft | £1,950 / £1,560（后者存疑） |
| Fizzy Lewisham – Brick Kiln Two / River Mill Two | 2016–17 | 1b 589–603 sq ft | £2,000–2,020 |
| Bale House（Bale & Anchor 塔楼） | 2024 | 1b 573 sq ft | £2,200–2,560 |

## 车费更正：TfL Single Fare Finder API 实测（Green Park，成人 PAYG 高峰单程，2026-11-04）
| 起点 | 高峰单程 |
|---|---|
| Stonebridge Park（Grand Union） | £3.90 |
| Lewisham DLR（DLR→Jubilee，不经国铁） | £3.60 |
| Southall、Woolwich（Elizabeth line）、Alperton、Wembley Park | £4.80 |
| Hayes & Harlington、Stanmore、Harrow-on-the-Hill | £5.30 |
| **Lewisham 国铁**（Southeastern→London Bridge→Jubilee） | **£5.90** |
| **Kidbrooke 国铁** | **£6.60** |

经国铁的 PAYG 单价高于纯 TfL。成人每日、每周封顶仍按区计算，所以每月买成人 Travelcard 最便宜：
- **Lewisham（国铁）：** 你 Z1-2 Travelcard £171.70 + 太太学生月票 £120.20 = **£292**；走 DLR = £276
- **Kidbrooke：** 你 Z1-3 Travelcard £201.60 + 太太 £141 = **£343**（之前写 £310，有误）

修正后的月总计：
- Lewisham Riverdale £2,421
- Lewisham Anchor £1,950：£2,544–2,559
- Kidbrooke Wallace Court £2,515
- Kidbrooke Pegler Square £2,565

## 全伦敦 build-to-rent 清单（2026-11-04）→ [btr_london_20261104.csv](btr_london_20261104.csv)

数据来源与合并方式：
- **Planning London Datahub API：** ≥50 套 market-for-rent 单元，且 rent ≥ 2× sale；状态为 Completed / Commenced / Approved。
- **HomeViews：** 运营商或描述中带 BTR 字样的楼盘，附住户评分。
- **Rightmove：** 11-01 抓取中由运营商挂牌的房源。
- 三个来源在 150 m 内的记录合并为一个楼盘。

清单共 211 个楼盘：
- 已存在（exists=yes）134 个，其中到 Green Park ≤45 分钟、非 co-living 的 112 个
- 在建 22 个，已批未建 55 个
- 52 个能和地图楼盘库（projects.json）对上，其余是地图上还没有的

局限：
- Datahub 的结构化数据大约从 2020 年才开始，较早的 BTR（例如 East Village、多数 Wembley Park 楼）只能靠 HomeViews 或 Rightmove 补。
- "Hello Neighbour"、"Settio"、"Home Made" 是租赁品牌或中介，不一定是新楼。
- The Quarters 实际是 co-living，但没有被自动标出。

≤ £1,900 有房源、值得看的（Rightmove 11-01 价，HomeViews 评分 / 评价数）：
| 到 GP | 楼 | 运营 | studio / 1b | HomeViews |
|---|---|---|---|---|
| 21 | Willesden Lane（Willesden Green） | DANDI | studio £1,607–1,835 | — |
| 26 | Mitre Yard（Kensal Green） | ila | studio £1,887 | — |
| 26 | Merevale House（Wembley Park） | Vonder / Tipi | studio £1,695–1,775；1b £1,895 | — |
| 29 | Ashbee, Brent Cross Town | — | studio £1,650 | — |
| 35 | Uncle Wembley | Uncle | — | 4.49 / 42 |
| 35 | Momento Hayes | Greystar | studio £1,660；1b £1,782–1,816 | **4.93 / 98** |
| 35 | Machine Works House（Hayes） | ila | 1b £1,680–1,700 | — |
| 36 | 330 Ealing Rd / Alperton Yard | ila | studio £1,625–1,655；1b £1,840 | — |
| 36 | Barking Wharf Square | Greystar（Momento Barking） | studio £1,425–1,505；1b £1,645–1,695 | — |
| 36 | Abbeville Apartments（Barking） | Grainger | 1b £1,730 | 4.08 / 76 |
| 37 | Plot W10 Wembley Stadium | DANDI Wembley | studio £1,420–1,500；1b £1,750 | — |
| 41 | Greenford Quay | Greystar | studio £1,455–1,797；1b £1,720–1,865 | — |
| 45 | GW2, Brentford | Vonder Village | studio £1,505–1,525；1b £1,730–1,750 | — |

有高分但这次没抓到 ≤£1,900 房源（多半更贵，可到官网查）：
- Equipment Works, Blackhorse Road（ila 4.38 / 106，Victoria 线 26 分钟）
- Sailmakers E14（Greystar 4.71 / 276）
- Dressage Court E2（Essential Living 4.72 / 206）
- Elephant Central（Get Living 4.46 / 149）
- Gessner Apartments, Tottenham Hale（2021，Victoria 线 25 分钟）

## BTR 面积与每平方英尺租金（Rightmove 11-01 广告面积）
DANDI（Willesden Lane、Harrow The Heights / Ferme House、Wembley 2 Stadium Way、Haydon Way）是 co-living：
- 面积 194–301 sq ft（18–28 m²），租金 £1,301–1,835，约 £5–9 / sq ft。
- 已在 btr_london_20261104.csv 标为 coliving。

| 楼 | 户型 | 面积 sq ft | 租金 | £/sq ft |
|---|---|---|---|---|
| Vonder Village, Turin Court（Brentford） | studio | 474 / 603 | £1,505 / £1,525 | 3.18 / 2.53 |
| Vonder Village, Turin Court | 1b | 484 / 538 | £1,750 / £1,730 | 3.62 / 3.22 |
| Vonder Skies, Akron / Vulcan House（Brentford） | 1b | 453–509 | £1,675–1,690 | 3.3–3.7 |
| Bradstowe House（Vonder，Harrow） | 1b | 497 / 506 / 620 | £1,695 / £1,725 / £1,765 | 3.41 / 3.41 / 2.85 |
| Machine Works House（ila，Hayes） | 1b | 565–568 | £1,680–1,700 | 2.98 |
| Aquifer House（ila，Ilford） | 1b | 583–600 | £1,750–1,900 | 3.0–3.2 |
| Greenford Quay（Greystar） | studio | 427–453 | £1,455–1,797 | 3.2–4.2 |
| Greenford Quay（Greystar） | 1b | 551–604 | £1,720–1,865 | 3.1 |
| Momento Barking（Greystar） | studio | 387–395 | £1,425–1,505 | 3.7–3.8 |
| Momento Barking（Greystar） | 1b | 530–554 | £1,645–1,695 | 3.0–3.1 |
| Abbeville（Grainger，Barking） | 1b | 538 | £1,730 | 3.22 |
| Momento Hayes（Greystar） | studio | 474 | £1,660 | 3.50 |
| Momento Hayes（Greystar） | 1b | 538 | £1,782–1,816 | 3.3–3.4 |
| Ashbee, Brent Cross Town | studio | 474 | £1,650 | 3.48 |
| Fleet at Albert Wharf（Greystar，Beckton） | 1b | 546–549 | £1,890–1,900 | 3.46 |
| Daimler House / Alperton Yard（ila） | studio | 425–426 | £1,625–1,655 | 3.8–3.9 |
| Daimler House / Alperton Yard（ila） | 1b | 569 | £1,840 | 3.23 |
| Merevale House（Vonder，Wembley Park） | studio | 414–441 | £1,695–1,775 | 4.0–4.1 |
| Merevale House | 1b | 411 | £1,895 | 4.61 |
| Mitre Yard（ila，Kensal Green） | studio | 421 | £1,887 | 4.48 |
| 对照：Grand Union | 1b / studio | 418 / 427 | £1,700 / £1,600 | 4.07 / 3.75 |

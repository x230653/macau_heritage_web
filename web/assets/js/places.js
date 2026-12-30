// Original print sheets. Each viewBox trims the seam and shows a single panel.
const south = ["south", 1536, 1024, [0, 342, 682, 1024]];
const central = ["central", 1774, 887, [0, 250, 480, 696, 887]];
const north = ["north", 1774, 887, [0, 222, 443, 665, 887]];

// Bind artwork and field prompts to stable POI ids, independent of list order.
const places = new Map([
  ["ep01-poi-1", [south, 0, "找找明代洋船石刻，沿著船帆的輪廓，數一數有幾根桅杆。"]],
  ["ep01-poi-2", [south, 1, "站在長廊一端，看看鵝黃色的尖拱怎樣一重疊著一重。"]],
  ["ep01-poi-3", [south, 2, "到榕樹下找一片樹影，看看它落在哪一種顏色的石磚上。"]],
  ["ep02-poi-1", [south, 3, "找一扇蠔殼窗，側身看看窗片透出的光有甚麼變化。"]],
  ["ep02-poi-2", [south, 4, "從石階下望向教堂，看看兩邊的鐘樓有甚麼不同。"]],
  ["ep02-poi-3", [south, 5, "找一根螺旋立柱，用目光跟著扭轉的紋路往上走。"]],
  ["ep03-poi-1", [central, 0, "站在廣場中間，找出薄荷綠和鵝黃色的兩幢建築。"]],
  ["ep03-poi-2", [central, 1, "抬頭看劇院的三角形山牆，找找正中央的裝飾。"]],
  ["ep03-poi-3", [central, 2, "沿著前棟找一找通往後花園的入口，留意光線的變化。"]],
  ["ep03-poi-4", [central, 3, "在教堂正面找一找，哪些線條把你的視線引向十字架？"]],
  ["ep04-poi-1", [central, 4, "沿著黑色石紋看過去，找出地面上的第一個浪尖。"]],
  ["ep04-poi-2", [central, 5, "找一幅藍白瓷磚畫，看看畫裡的景物跨過幾塊磚。"]],
  ["ep04-poi-3", [central, 6, "在滿洲窗上挑一塊彩色玻璃，看看窗外的光變成甚麼顏色。"]],
  ["ep04-poi-4", [central, 7, "找找明黃色牆面上的白色花紋，哪一處最像花瓣？"]],
  ["ep05-poi-1", [north, 0, "從石階下逐層往上看，在牌坊的浮雕中找一朵花。"]],
  ["ep05-poi-2", [north, 1, "找一個能同時望見哪吒廟和大三巴的位置，比較兩者的輪廓。"]],
  ["ep05-poi-3", [north, 2, "靠近看一看古城牆，找出牆身中顆粒大小不同的地方。"]],
  ["ep05-poi-4", [north, 3, "順著古炮的方向望出去，看看你認得哪一幢現代建築。"]],
  ["ep06-poi-1", [north, 4, "站在前地找一找鐘樓，它在教堂正門的哪一邊？"]],
  ["ep06-poi-2", [north, 5, "從園中望向白色莊園，看看哪一扇窗被樹影遮住了。"]],
  ["ep06-poi-3", [north, 6, "在小徑上安靜地站一會，找出樹木間的馬禮遜教堂。"]],
  ["ep06-poi-4", [north, 7, "找一個能同時看見燈塔和小教堂的角度，看看兩者共用了哪些顏色。"]]
]);

export function mission(id) {
  return places.get(id)?.[2] || "看看四周，找一個讓你記住這一站的細節。";
}

export function printFor(id) {
  const entry = places.get(id);
  if (!entry) return null;
  const [[name, width, height, rows], cell] = entry;
  const row = Math.floor(cell / 2);
  const x = (cell % 2) * width / 2 + 5;
  const y = rows[row] + 4;
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", [x, y, width / 2 - 10, rows[row + 1] - y - 4].join(" "));
  svg.setAttribute("preserveAspectRatio", "xMidYMid slice");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("print");
  const image = document.createElementNS(ns, "image");
  image.setAttribute("width", width);
  image.setAttribute("height", height);
  image.setAttribute("href", "./assets/images/" + name + ".webp");
  svg.append(image);
  return svg;
}

// Short editorial lines for four-stop routes on the smallest screens.
export const shortQuotes = {
  ep03: "四座世遺，圍出一張南歐明信片。",
  ep04: "沿著黑白石浪，找一座青花瓷花園。",
  ep05: "轉過牌坊，尋找四百年的夯土牆。",
  ep06: "從花王堂出發，到燈塔看日落。"
};

export const offers = {
  "ad-south-coffee": ["手沖咖啡 × 現烤葡撻 9 折券", "cafe"],
  "ad-central-souvenir": ["大三巴手工杏仁餅試吃券", "biscuit"],
  "ad-heights-dining": ["松山咖啡館 × 葡國菜晚餐", "dinner"]
};

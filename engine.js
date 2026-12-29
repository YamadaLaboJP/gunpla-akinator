// ガンプラ・アキネーター エンジン（商品属性＋機体属性）
// ブラウザとNodeシミュレーションの両方で使う。

const FLAG_QUESTIONS = [
  ["uc", "宇宙世紀の作品のキットですか？"],
  ["gundamName", "商品名に「ガンダム」が入っていますか？"],
  ["zakuName", "商品名に「ザク」が入っていますか？"],
  ["char", "シャア専用機ですか？"],
  ["clear", "クリアカラーですか？"],
  ["verKa", "Ver.Kaですか？"],
  ["coating", "コーティングやメタリック等の特殊仕上げですか？"],
  ["weaponSet", "武器やパーツだけのセットですか？"],
  ["set", "複数機や付属品とのセット商品ですか？"],
  ["ver2", "Ver.2.0やREVIVE等のリニューアル版ですか？"],
  ["fullArmor", "フルアーマー仕様ですか？"],
  ["limitedName", "商品名に「限定」が入っていますか？"],
  ["limitedChannel", "プレバン・イベント・ガンダムベース等の限定販売ですか？"],
  ["ecopla", "エコプラですか？"],
  ["ship", "戦艦や艦船のキットですか？"],
];

const MECHA_QUESTIONS = [
  ["protagonist", "主人公が乗る機体ですか？"],
  ["massProduction", "量産機ですか？"],
  ["custom", "特定パイロットの専用機・カスタム機ですか？"],
  ["enemySide", "敵側の機体ですか？"],
  ["transform", "変形しますか？"],
  ["combine", "合体しますか？"],
  ["amphibious", "水陸両用ですか？"],
  ["funnel", "ファンネルやビット等の遠隔兵器を使いますか？"],
  ["monoeye", "モノアイですか？"],
  ["horn", "頭に角やアンテナがありますか？"],
  ["wings", "翼がありますか？"],
  ["shield", "盾を持っていますか？"],
  ["humanoid", "人型の機体ですか？"],
  ["gundamType", "ガンダムタイプの機体ですか？"],
  ["pilotFemale", "パイロットは女性ですか？"],
];

function buildQuestions(kits) {
  const questions = [];
  const add = (id, text, test) => questions.push({ id, text, test });

  const countBy = (key) => {
    const counts = new Map();
    for (const kit of kits) {
      const values = Array.isArray(kit[key]) ? kit[key] : [kit[key]];
      for (const value of values) {
        if (value) counts.set(value, (counts.get(value) || 0) + 1);
      }
    }
    return counts;
  };

  for (const [grade, count] of countBy("grade")) {
    if (count >= 15) add("grade:" + grade, grade + "ですか？", (k) => k.grade === grade);
  }
  for (const [scale, count] of countBy("scale")) {
    if (count >= 15) add("scale:" + scale, scale + "スケールですか？", (k) => k.scale === scale);
  }
  add("scale:none", "スケール表記のないキットですか？", (k) => !k.scale);
  for (const [channel, count] of countBy("channel")) {
    if (count >= 15) add("channel:" + channel, channel + "の商品ですか？", (k) => k.channel === channel);
  }
  add("channel:general", "一般販売の商品ですか？", (k) => !k.channel);
  for (const [series, count] of countBy("series")) {
    if (count >= 20) {
      add("series:" + series, "「" + series + "」のキットですか？",
        (k) => k.series.includes(series));
    }
  }
  add("series:none", "作品タグのない商品ですか？", (k) => k.series.length === 0);
  for (const price of [1000, 2000, 3000, 4000, 5000, 8000, 12000, 20000]) {
    add("price>=" + price, "定価は" + price.toLocaleString() + "円以上ですか？",
      (k) => k.price >= price);
  }
  for (const year of [1990, 1995, 2000, 2005, 2010, 2015, 2020, 2023]) {
    add("year>=" + year, year + "年以降に発売されたキットですか？",
      (k) => k.year >= year);
  }
  for (const [flag, text] of FLAG_QUESTIONS) {
    add("flag:" + flag, text, (k) => k.flags.includes(flag));
  }
  for (const [attr, text] of MECHA_QUESTIONS) {
    add("mecha:" + attr, text, (k) => k.mecha && k.mecha[attr] === true);
  }
  for (const color of ["白", "赤", "青", "緑", "黒", "金"]) {
    add("color:" + color, "主に" + color + "い機体ですか？",
      (k) => k.mecha && k.mecha.color === color);
  }
  const pilotCounts = new Map();
  for (const kit of kits) {
    const pilot = kit.mecha && kit.mecha.pilot;
    if (pilot) pilotCounts.set(pilot, (pilotCounts.get(pilot) || 0) + 1);
  }
  for (const [pilot, count] of pilotCounts) {
    if (count >= 12) {
      add("pilot:" + pilot, "パイロットは" + pilot + "ですか？",
        (k) => k.mecha && k.mecha.pilot === pilot);
    }
  }
  return questions;
}

class Akinator {
  constructor(kits) {
    this.kits = kits;
    this.questions = buildQuestions(kits);
    this.reset();
  }

  reset() {
    this.weights = new Float64Array(this.kits.length).fill(1 / this.kits.length);
    this.asked = new Set();
    this.rejected = new Set();
    this.questionCount = 0;
  }

  top(count) {
    return [...this.weights.keys()]
      .sort((a, b) => this.weights[b] - this.weights[a])
      .slice(0, count)
      .map((index) => ({ kit: this.kits[index], probability: this.weights[index] }));
  }

  nextQuestion() {
    let best = null;
    let bestScore = -1;
    for (const question of this.questions) {
      if (this.asked.has(question.id)) continue;
      let pYes = 0;
      for (let i = 0; i < this.kits.length; i++) {
        if (question.test(this.kits[i])) pYes += this.weights[i];
      }
      if (pYes < 0.02 || pYes > 0.98) continue;
      let score = -(pYes * Math.log2(pYes) + (1 - pYes) * Math.log2(1 - pYes));
      // 発売年・価格の二分探索は当て感がないので割引く
      if (question.id.startsWith("year>=") || question.id.startsWith("price>=")) {
        score *= 0.55;
      }
      if (score > bestScore) {
        bestScore = score;
        best = question;
      }
    }
    return best;
  }

  answer(question, answer) {
    this.asked.add(question.id);
    this.questionCount++;
    if (answer === "unknown") return;
    let total = 0;
    for (let i = 0; i < this.kits.length; i++) {
      const match = question.test(this.kits[i]) === (answer === "yes");
      this.weights[i] *= match ? 0.95 : 0.05;
      total += this.weights[i];
    }
    for (let i = 0; i < this.kits.length; i++) this.weights[i] /= total;
  }

  rejectTop() {
    const [top] = this.top(1);
    const index = this.kits.indexOf(top.kit);
    this.rejected.add(index);
    this.weights[index] = 0;
    const total = [...this.weights].reduce((sum, w) => sum + w, 0);
    if (total > 0) {
      for (let i = 0; i < this.kits.length; i++) this.weights[i] /= total;
    }
  }
}

if (typeof module !== "undefined") {
  module.exports = { Akinator, buildQuestions };
}

// 商品属性版エンジンのシミュレーション
const fs = require("fs");
const { Akinator } = require("./engine.js");

const KITS = eval(fs.readFileSync(__dirname + "/data.js", "utf8").replace("const KITS =", "") );

const MAX_QUESTIONS = 25;
const GUESS_THRESHOLD = 0.5;
const SAMPLES = 200;

let correct = 0;
let totalQuestions = 0;
const misses = [];

for (let sample = 0; sample < SAMPLES; sample++) {
  const target = KITS[Math.floor(Math.random() * KITS.length)];
  const game = new Akinator(KITS);
  let guessed = null;
  while (game.questionCount < MAX_QUESTIONS) {
    const [top] = game.top(1);
    if (top.probability >= GUESS_THRESHOLD && game.questionCount >= 5) {
      guessed = top.kit;
      break;
    }
    const question = game.nextQuestion();
    if (!question) break;
    game.answer(question, question.test(target) ? "yes" : "no");
  }
  if (!guessed) guessed = game.top(1)[0].kit;
  totalQuestions += game.questionCount;
  if (guessed === target) {
    correct++;
  } else if (misses.length < 10) {
    misses.push({ target: target.name, guessed: guessed.name, questions: game.questionCount });
  }
}

console.log(`kits=${KITS.length} samples=${SAMPLES}`);
console.log(`correct=${correct}/${SAMPLES} avgQuestions=${(totalQuestions / SAMPLES).toFixed(1)}`);
for (const miss of misses) {
  console.log(`miss (${miss.questions}q): ${miss.target} -> ${miss.guessed}`);
}

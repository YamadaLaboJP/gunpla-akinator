const MAX_QUESTIONS = 25;
const GUESS_THRESHOLD = 0.5;

const game = new Akinator(KITS);
let currentQuestion = null;

const statusElement = document.getElementById("status");
const questionElement = document.getElementById("question");
const answersElement = document.getElementById("answers");
const resultElement = document.getElementById("result");
const resultNameElement = document.getElementById("resultName");
const resultImageElement = document.getElementById("resultImage");
const resultMetaElement = document.getElementById("resultMeta");
const candidateListElement = document.getElementById("candidateList");

function renderCandidates() {
  candidateListElement.innerHTML = "";
  for (const { kit, probability } of game.top(5)) {
    const item = document.createElement("li");
    item.textContent = kit.name + " ";
    const prob = document.createElement("span");
    prob.className = "prob";
    prob.textContent = Math.round(probability * 100) + "%";
    item.appendChild(prob);
    candidateListElement.appendChild(item);
  }
}

function showGuess() {
  const [top] = game.top(1);
  currentQuestion = null;
  questionElement.textContent = "";
  answersElement.hidden = true;
  resultElement.hidden = false;
  resultNameElement.textContent = top.kit.name;
  resultMetaElement.textContent =
    top.kit.release + "発売 / " + top.kit.price.toLocaleString() + "円"
    + (top.kit.channel ? " / " + top.kit.channel : " / 一般販売");
  if (top.kit.imageUrl) {
    resultImageElement.src = top.kit.imageUrl;
    resultImageElement.alt = top.kit.name;
    resultImageElement.hidden = false;
  } else {
    resultImageElement.hidden = true;
  }
  statusElement.textContent = game.questionCount + "問で予想（確信度"
    + Math.round(top.probability * 100) + "%）";
  renderCandidates();
}

function showNextQuestion() {
  const [top] = game.top(1);
  if ((top.probability >= GUESS_THRESHOLD && game.questionCount >= 5)
      || game.questionCount >= MAX_QUESTIONS) {
    showGuess();
    return;
  }
  currentQuestion = game.nextQuestion();
  if (!currentQuestion) {
    showGuess();
    return;
  }
  resultElement.hidden = true;
  answersElement.hidden = false;
  statusElement.textContent = "質問 " + (game.questionCount + 1) + " / " + MAX_QUESTIONS
    + "（候補 " + KITS.length.toLocaleString() + "件）";
  questionElement.textContent = currentQuestion.text;
  renderCandidates();
}

answersElement.addEventListener("click", (event) => {
  const answer = event.target.dataset.answer;
  if (!answer || !currentQuestion) return;
  game.answer(currentQuestion, answer);
  showNextQuestion();
});

document.getElementById("correctButton").addEventListener("click", () => {
  statusElement.textContent = "当たった。";
  resultElement.hidden = true;
  questionElement.textContent = "ありがとう。もう一回やるなら最初からどうぞ。";
});

document.getElementById("wrongButton").addEventListener("click", () => {
  game.rejectTop();
  showNextQuestion();
});

document.getElementById("restartButton").addEventListener("click", () => {
  game.reset();
  showNextQuestion();
});

showNextQuestion();

"use strict";
// Only checks the explicit offline response. It is not an exam or monitoring system.
const el = (id) => document.getElementById(id);
const form = el("independent-practice");
form.hidden=false;
form.addEventListener("submit",(event)=>{
  event.preventDefault();
  const data=new FormData(form);
  const first=String(data.get("source") || "").trim();
  const second=String(data.get("apparent") || "").trim();
  const reason=String(data.get("why") || "");
  const shape=/^\d+(?:\.\d+)?$/;
  if (!shape.test(first) || !shape.test(second) || !reason) {
    el("answer-status").textContent="请先填两个非负数字，并选择你的理由，再核对。";
    el("answer-status").hidden=false;
    return;
  }
  const answer = Number(first)===Number(item.source) && Number(second)===Number(item.apparent);
  const why=reason===item.reason;
  const intro=answer && why?"数字和理由都相符。":answer?"数字相符，再核对理由。":"先对照频带和原始源，不要把两者混成一个数字。";
  el("answer-status").textContent=intro+" "+item.explanation;
  el("answer-status").hidden=false;
});

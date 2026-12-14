const command = input();

async function dispatch(workers, resume) {
  const capacity = Math.max(0, 4 - workers.filter(worker => worker.running).length);
  const ready = workers.filter(worker => !worker.running).slice(0, capacity);
  const reserved = ready.length ? await reserve({ ids: ready.map(worker => worker.id) }) : [];
  const tasks = ready.filter(worker => reserved.includes(worker.id));
  const running = workers.filter(worker => worker.running || (ready.includes(worker) && !reserved.includes(worker.id)))
    .map(worker => worker.id);
  return { kind: tasks.length ? "dispatch" : "wait", tasks, running, resume };
}

async function pending() {
  const offer = await currentOffer();
  if (!offer) throw Error("The pending offer changed. Refresh the workflow.");
  if (offer.workers.length) return dispatch(offer.workers, "predict");
  return { kind: "ask", offer: offer.id, phase: offer.kind, questions: offer.questions };
}

async function plan() {
  for (let attempt = 0; attempt < 12; attempt++) {
    const state = await status({ include_work: true });
    if (state.terminal) return state.terminal;
    if (Object.values(state.health.corrupt_lines).some(count => count > 0)) {
      return finish({ kind: "blocked", reason: "Some ledger records could not be read. Review the doctor report before continuing." });
    }
    if (state.offer) return pending();
    if (state.health.current_stage === "complete") {
      return finish({ kind: "complete", reason: "The compiled SOUL passed the workflow and independent validation gates." });
    }

    const batch = state.batch;
    if (batch.actions.length) {
      for (const action of batch.actions) await perform(action);
      continue;
    }
    if (batch.workers.length) return dispatch(batch.workers, "work");
    if (batch.main?.kind === "pause for human review") {
      return finish({ kind: "blocked", reason: batch.main.context });
    }
    if (state.exchanges <= 0) {
      return finish({ kind: "blocked", reason: "The 15-message budget ended before all gates passed." });
    }
    if (batch.held_out.length) {
      const size = Math.ceil(batch.held_out.length / state.exchanges);
      if (size > 3) {
        return finish({ kind: "blocked", reason: "The remaining held-out cases do not fit the interview budget." });
      }
      await offer({ kind: "held_out", cases: batch.held_out.slice(0, size).map(question => question.id) });
      return pending();
    }
    if (batch.main) return { kind: "compose", context: batch.main.context, exchanges: state.exchanges };
    if ((await status()).health.current_stage === "complete") continue;
    return finish({ kind: "blocked", reason: "No work is eligible at the current gate. Review the doctor report." });
  }
  return { kind: "continue", reason: "More deterministic work is ready." };
}

switch (command.kind) {
  case "plan":
    return await plan();
  case "propose": {
    const proposed = await offer({
      kind: "interview", question: command.question, title: command.title, roots: command.roots ?? [],
    });
    if (proposed.kind === "complete" || proposed.kind === "blocked") return proposed;
    return await pending();
  }
  case "reply":
    await reply({ offer: command.offer, answers: command.answers, reading: command.reading });
    return await plan();
  case "restart":
    await restart();
    return await plan();
  case "retry":
    await release({ id: command.id });
    return await plan();
  default:
    throw Error("Expected plan, propose, reply, retry or restart.");
}

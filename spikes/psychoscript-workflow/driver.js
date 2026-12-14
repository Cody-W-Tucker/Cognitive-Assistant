// PsychoScript guest. The only authority it has is the tools supplied by the host.
const state = input();
const turnLimit = 15;

function prompt(phase, pending) {
  return { kind: "question", phase, pending, messages: state.messages + 1, text: pending.text };
}

function finish(kind, text, details) {
  return { kind, messages: state.messages + 1, text, details };
}

async function advance() {
  if (state.phase === "start") {
    return prompt("discovery", await prepareQuestion(0));
  }

  if (state.phase === "discovery") {
    const answer = await fileAnswer(state.pending, state.answer);
    const discovery = await Promise.allSettled([
      extractEvidence(answer),
      comparePredictions(state.pending, answer),
    ]);
    const failed = discovery.filter(result => result.status === "rejected");
    if (failed.length) return finish("blocked", "Some interview work could not be filed.", failed.map(result => String(result.reason)));
    await settleSituations(state.pending, discovery[0].value, discovery[1].value);
    const readiness = await checkReadiness();

    if (!readiness.ready) {
      // Reserve one question/answer per required validation batch plus the handoff.
      if (state.messages + 2 + 2 * readiness.validationBatches + 1 > turnLimit) {
        return finish("blocked", "The interview reached its budget without enough evidence to compile.", readiness.details);
      }
      return prompt("discovery", await prepareQuestion(state.pending.index + 1, readiness.details));
    }
    if (state.messages + 2 * readiness.validationBatches + 1 > turnLimit) {
      return finish("blocked", "There is insufficient room for independent validation in this interview.", readiness.details);
    }

    const profiles = await Promise.all(readiness.profiles.map(profile => prepareCompile(profile)));
    const drafts = await Promise.allSettled(profiles.flatMap(profile =>
      [1, 2, 3].map(slot => draftCandidate(profile, slot))
    ));
    if (drafts.some(result => result.status === "rejected")) {
      return finish("blocked", "Some draft candidates did not finish.", drafts.filter(result => result.status === "rejected").map(result => String(result.reason)));
    }
    await Promise.all(profiles.map(profile => synthesizeProfile(profile)));
    await assembleArtifacts(profiles);
    const compile = await gate("compile");
    if (!compile.ok) return finish("blocked", "The SOUL was drafted, but the compile checks did not pass.", compile.details);
    const replay = await replayArtifacts(readiness.profiles);
    if (!replay.ok) return finish("blocked", "The compiled SOUL did not pass independent replay.", replay.details);
    return prompt("validation", await prepareHeldOut(readiness.profiles, 0));
  }

  if (state.phase === "validation") {
    const round = await judgeHeldOut(state.pending, state.answer);
    if (round.matched && round.remaining && state.messages + 3 <= turnLimit) {
      return prompt("validation", await prepareHeldOut(state.pending.profiles, state.pending.index + 1));
    }
    const verdict = await gate("complete");
    if (verdict.ok) return finish("complete", "Your SOUL is compiled and has passed independent validation.", verdict.details);
    return finish("blocked", "The SOUL is compiled, but validation is incomplete or failed.", verdict.details);
  }

  return finish("blocked", "The workflow could not resume from its recorded phase.", [state.phase]);
}

try {
  return await advance();
} catch (error) {
  return finish("blocked", "I couldn't finish this step. Work already recorded is still available.", [String(error)]);
}

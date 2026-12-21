let
  modes = {
    execution = "Produce, change, run, send, or verify a named result now without reopening the decision.";
    scaffolding = "Inspect, map dimensions, compare options, give decision criteria, or recommend a path rather than making an immediate change.";
    diagnosis = "Investigate why an observed behavior is wrong from evidence and identify the cause or smallest corrective change.";
    support = "Carry, compress, or draft from substantially known material without starting a new investigation or framework.";
  };
in
{
  ca-mode-radar = {
    learnFromTeacher = true;
    calibrateOn = [
      "human"
      "imported"
      "teacher"
    ];
    calibrationShare = 0.2;
    questions = {
      requested_mode = {
        type = "choice";
        instructions = "What kind of help does the user request in this turn? Classify the work they want done, not the topic they mention. Prefer the explicitly requested deliverable or question.";
        criteria = modes;
      };
      delivered_mode = {
        type = "choice";
        instructions = "Classify the dominant user-facing work product in the assistant reply. Do not infer intent from an opening promise; classify what was actually delivered.";
        criteria = modes;
      };
    };
  };
}

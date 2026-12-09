export const SELF_SESSION_SENTINEL = "<!-- ca-improve:self-session -->";

function escapeRegExp(text) {
  return text.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function jsonInner(text) {
  return JSON.stringify(text).slice(1, -1);
}

const SENTINEL_PATTERN = new RegExp(
  `(?:^\\s*|"(?:text|content|message)"\\s*:\\s*")${escapeRegExp(jsonInner(SELF_SESSION_SENTINEL))}`,
);


export function headHasSelfSentinel(text) {
  return text.startsWith(SELF_SESSION_SENTINEL) || SENTINEL_PATTERN.test(text);
}

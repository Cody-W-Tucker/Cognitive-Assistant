const HARNESS = "@harness@"

export default function (pi) {
  pi.on("agent_before_settle", async (event, ctx) => {
    const result = await pi.exec(HARNESS, ["turn", "--hook=text", ctx.cwd], { timeout: 300_000 })
    if (result.code !== 1 || !result.stdout.trim()) return
    return {
      entries: [
        ...event.entries,
        { type: "custom_message", customType: "playbook", content: result.stdout.trim(), display: true },
      ],
      continue: true,
    }
  })
}

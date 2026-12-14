import { execFile } from "node:child_process"

const HARNESS = "@harness@"

function check(directory) {
  return new Promise((resolve) => {
    execFile(HARNESS, ["turn", "--hook=text", directory], { timeout: 300_000, maxBuffer: 1 << 20 }, (error, stdout) => {
      if (error && error.code !== 1) console.error(`[playbook] ${error.message}`)
      resolve(error?.code === 1 ? stdout.trim() : "")
    })
  })
}

function setup(ctx) {
  const stop = new AbortController()
  const loop = (async () => {
    const events = ctx.event.subscribe({ types: ["session.execution.succeeded"], signal: stop.signal })
    for await (const event of events) {
      const sessionID = event.data?.sessionID
      if (!sessionID) continue
      try {
        const session = await ctx.session.get({ sessionID })
        if (!session || session.parentID) continue
        const directory = session.location?.directory || ctx.location?.directory
        if (directory !== ctx.location?.directory) continue
        const report = await check(directory)
        if (report) await ctx.session.prompt({ sessionID, text: report })
      } catch (error) {
        console.error(`[playbook] ${error?.message || error}`)
      }
    }
  })().catch(() => {})

  return async () => {
    stop.abort()
    await loop
  }
}

export default { id: "playbook", setup }

// EffectHandlerLab.cj
// Portable Cangjie. No files or network requests are made.
// cjc EffectHandlerLab.cj -o lab && ./lab

type Reply = Option<String>
enum Step {
    | Done(Reply)
    | Need(String, (Reply) -> Step)
}

func k2(r: Reply): Step { Done(r) }

func k1(r: Reply): Step {
    if (r.isSome()) { return Done(r) }
    Need("backup", k2)
}

func start(): Step { Need("primary", k1) }

func visit(step: Step): Unit {
    match (step) {
        case Done(r) => println(r)
        case Need(_, k) =>
            visit(k(Some("v2")))
            visit(k(None))
    }
}

// A test event loop. A callback is saved, then completed explicitly.
var waiting: Option<(Reply) -> Unit> = None
var sentTo = ""
var finished = false
func fetchAsync(host: String, callback: (Reply) -> Unit): Unit {
    requireTrue(waiting.isNone())
    sentTo = host
    waiting = Some(callback)
    println("Request: " + host)
}

func drive(step: Step): Unit {
    match (step) {
        case Done(r) => show(r)
        case Need(host, k) =>
            fetchAsync(host) { reply =>
                drive(k(reply))
            }
    }
}

func show(r: Reply): Unit {
    finished = true
    println(r)
}

func complete(r: Reply) {
    let callback = waiting.getOrThrow()
    waiting = None
    callback(r)
}

func timeoutRate(host: String): Float64 {
    match (host) {
        case "primary" => 0.10
        case "backup" => 0.20
        case "mirror" => 0.25
        case _ => throw Exception("Unknown host")
    }
}

func risk(step: Step): Float64 {
    match (step) {
        case Done(r) => if (r.isNone()) { 1.0 } else { 0.0 }
        case Need(host, k) =>
            let p = timeoutRate(host)
            (1.0 - p) * risk(k(Some("v2"))) + p * risk(k(None))
    }
}

func k2WithMirror(r: Reply): Step {
    if (r.isSome()) { return Done(r) }
    Need("mirror", k2)
}
func k1WithMirror(r: Reply): Step {
    if (r.isSome()) { return Done(r) }
    Need("backup", k2WithMirror)
}

func broken(r: Reply): Step { Done(r) }

func countPaths(step: Step): Int64 {
    match (step) {
        case Done(_) => 1
        case Need(_, k) =>
            countPaths(k(Some("v2"))) + countPaths(k(None))
    }
}

func testResponse(step: Step, up: String): Reply {
    match (step) {
        case Done(r) => r
        case Need(host, k) =>
            let reply: Reply = if (host == up) { Some("v2") } else { None }
            testResponse(k(reply), up)
    }
}

// Reify cache operations. Stop carries the result of validation.
// Write has a zero-argument continuation because it has no payload to return.
enum CacheStep {
    | Read((String) -> CacheStep)
    | Write(String, () -> CacheStep)
    | Stop(Bool)
}

func run(s: String, op: CacheStep): (Bool, String) {
    match (op) {
        case Read(k) => run(s, k(s))
        case Write(v, k) => run(v, k())
        case Stop(ok) => (ok, s)
    }
}

func preview(data: String, valid: (String) -> Bool): CacheStep {
    Write(data, { => Read({ cfg => Stop(valid(cfg)) }) })
}

func decide(old: String, data: String, valid: (String) -> Bool): String {
    let (ok, draft) = run(old, preview(data, valid))
    if (ok && draft != old) { return draft }
    old
}

// Both experiments use the same three outcomes in the same order.
func cacheTrace(shared: Bool): String {
    var state = "v1"
    var trace = ""
    for (up in ["primary", "backup", "offline"]) {
        if (!shared) { state = "v1" }
        let result = testResponse(start(), up)
        match (result) {
            case Some(data) => state = data
            case None => ()
        }
        trace += (if (trace.isEmpty()) { "" } else { ", " }) + state
    }
    trace
}

func requireTrue(ok: Bool): Unit {
    if (!ok) { throw Exception("Check failed") }
}

main() {
    println("One asynchronous execution:")
    drive(start())
    requireTrue(!finished && waiting.isSome() && sentTo == "primary")
    complete(None)
    requireTrue(!finished && waiting.isSome() && sentTo == "backup")
    complete(Some("v2"))
    requireTrue(finished && waiting.isNone())

    println("All paths:")
    let root = start()
    visit(root)
    println("Traversal complete")
    requireTrue(countPaths(root) == 3)
    requireTrue(testResponse(root, "backup") == Some("v2"))
    requireTrue(testResponse(root, "offline").isNone())
    let bug = Need("primary", broken)
    requireTrue(testResponse(root, "primary") == Some("v2"))
    requireTrue(testResponse(bug, "primary") == Some("v2"))
    requireTrue(testResponse(bug, "backup").isNone())
    requireTrue(countPaths(bug) == 2)

    let withMirror = Need("primary", k1WithMirror)
    requireTrue(countPaths(withMirror) == 4)
    requireTrue(risk(root) > 0.019999 && risk(root) < 0.020001)
    requireTrue(risk(withMirror) > 0.004999 && risk(withMirror) < 0.005001)
    println("Timeout risk:")
    println(risk(root))
    println(risk(withMirror))
    requireTrue(cacheTrace(false) == "v2, v2, v1")
    requireTrue(cacheTrace(true) == "v2, v2, v2")
    println("Isolated: " + cacheTrace(false))
    println("Shared: " + cacheTrace(true))

    let accept = { s: String => s == "v2" }
    let reject = { _: String => false }
    requireTrue(run("v1", preview("v2", reject)) == (false, "v2"))
    requireTrue(run("v1", preview("v2", accept)) == (true, "v2"))
    requireTrue(decide("v1", "v2", reject) == "v1")
    requireTrue(decide("v1", "v2", accept) == "v2")
    println("Rejected: " + decide("v1", "v2", reject))
    println("Accepted: " + decide("v1", "v2", accept))
    println("All checks passed.")
}


// EffectHandlerNative.cj
// Tested with Cangjie 1.2.1 and stdx v1.2.1. Requires a compatible stdx
// installation and the compiler switches --experimental --enable-eh.
// No network or file access. All delivery and transport results are simulated.

import stdx.effect.Command

class Ask <: Command<Int64> {}

func endHere(): Int64 {
    try {
        10 + (perform Ask())
    } handle (_: Ask) {
        2
    }
}

func resumeHere(): Int64 {
    try {
        10 + (perform Ask())
    } handle (_: Ask) {
        resume with 2
    }
}

type Reply = Option<String>

class Fetch <: Command<Reply> {
    Fetch(public let host: String) {}
}

func download(): Reply {
    let first = perform Fetch("primary")
    if (first.isSome()) { return first }
    return perform Fetch("backup")
}

func simulate(up: String, run: () -> Unit): Unit {
    try {
        run()
    } handle (q: Fetch) {
        let r: Reply = if (q.host == up) {
            Some("v2")
        } else { None }
        resume with r
    }
}

class ReadCache <: Command<String> {}
class WriteCache <: Command<Unit> {
    WriteCache(public let data: String) {}
}

func load(): String {
    match (download()) {
        case Some(data) =>
            perform WriteCache(data)
            return data
        case None => return perform ReadCache()
    }
}

class Cache {
    var data = "v1"
}

func withCache(run: () -> Unit): Unit {
    let cache = Cache()
    try {
        run()
    } handle (_: ReadCache) {
        resume with cache.data
    } handle (w: WriteCache) {
        cache.data = w.data
        resume with ()
    }
}

func eachPath(run: () -> Unit): Unit {
    for (up in ["primary", "backup", "offline"]) {
        simulate(up, run)
    }
}

// Both tests give the same primary timeout, but only one resumes.
func stopOnTimeout(): Reply {
    try {
        download()
    } handle (q: Fetch) {
        if (q.host == "primary") {
            None
        } else {
            resume with Some("v2")
        }
    }
}

func backupTest(run: () -> Reply): Reply {
    try {
        run()
    } handle (q: Fetch) {
        if (q.host == "primary") {
            resume with None
        } else {
            resume with Some("v2")
        }
    }
}

func noRetry(): Reply {
    return perform Fetch("primary")
}

// Replaying a fixed prefix does not require a multi-shot runtime.
enum Step {
    | Done(Reply)
    | Need(String, (Reply) -> Step)
}

class Script {
    private var index: Int64 = 0
    Script(private let answers: Array<Reply>) {}

    func hasNext(): Bool { index < answers.size }

    func next(): Reply {
        let r = answers[index]
        index++
        r
    }
}

// Allocate a new, independent array for each branch.
func append(plan: Array<Reply>, r: Reply): Array<Reply> {
    Array<Reply>(plan.size + 1, { i =>
        if (i < plan.size) { plan[i] } else { r }
    })
}

func probe(plan: Array<Reply>): Step {
    let script = Script(plan)
    try {
        Done(download())
    } handle (q: Fetch) {
        if (script.hasNext()) {
            resume with script.next()
        } else {
            Need(q.host, { r => probe(append(plan, r)) })
        }
    }
}

func describe(step: Step): Unit {
    match (step) {
        case Done(r) =>
            print("Done: ")
            println(r)
        case Need(host, _) => println("Need: " + host)
    }
}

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

func countPaths(step: Step): Int64 {
    match (step) {
        case Done(_) => 1
        case Need(_, k) =>
            countPaths(k(Some("v2"))) + countPaths(k(None))
    }
}

func requireTrue(ok: Bool): Unit {
    if (!ok) { throw Exception("Check failed") }
}

func ignoreWrite(old: String): String {
    try { load() } handle (_: ReadCache) {
        resume with old
    } handle (_: WriteCache) {
        resume with ()
    }
}

func stage(old: String, valid: (String) -> Bool): String {
    try { load() } handle (_: ReadCache) {
        resume with old
    } handle (w: WriteCache) {
        if (valid(w.data)) {
            resume with ()
        } else {
            old
        }
    }
}

// A preview must visit all recipients without claiming a delivery.
class Send <: Command<Bool> {
    Send(public let name: String) {}
}

func sendAll(names: Array<String>): Int64 {
    var sent: Int64 = 0
    for (name in names) {
        let delivered = perform Send(name)
        if (delivered) { sent++ }
    }
    sent
}

func previewAll(): Int64 {
    try {
        sendAll(["Ada", "Lin", "Kai"])
    } handle (q: Send) {
        println(q.name)
        resume with false
    }
}

main() {
    println("Addition:")
    println(endHere())
    println(resumeHere())
    println("Same timeout, two outcomes:")
    println(stopOnTimeout())
    println(backupTest(download))
    requireTrue(stopOnTimeout().isNone())
    requireTrue(backupTest(download) == Some("v2"))

    println("Regression:")
    println(backupTest(download))
    println(backupTest(noRetry))
    requireTrue(backupTest(download) == Some("v2"))
    requireTrue(backupTest(noRetry).isNone())
    println("Replay:")
    describe(probe([]))
    describe(probe([None]))
    describe(probe([None, Some("v2")]))
    println("One run:")
    let root = probe([])
    drive(root)
    requireTrue(!finished && waiting.isSome() && sentTo == "primary")
    complete(None)
    requireTrue(!finished && waiting.isSome() && sentTo == "backup")
    complete(Some("v2"))
    requireTrue(finished && waiting.isNone())
    println("All paths:")
    visit(root)
    requireTrue(countPaths(root) == 3)
    println("Reachable paths:")
    println(countPaths(root))
    println("Timeout risk:")
    println(risk(root))
    requireTrue(risk(root) > 0.019999 && risk(root) < 0.020001)
    println("Isolated:")
    eachPath { =>
        withCache { => println(load()) }
    }
    println("Shared:")
    withCache { =>
        eachPath { => println(load()) }
    }
    println("Write ignored, still resumed:")
    simulate("backup") { => println(ignoreWrite("v1")) }
    println("Validation:")
    let accept = { s: String => s == "v2" }
    let reject = { _: String => false }
    simulate("backup") { =>
        println(stage("v1", reject))
        println(stage("v1", accept))
    }
    simulate("offline") { => println(stage("v1", accept)) }

    println("Preview:")
    let sent = previewAll()
    println(sent)
    requireTrue(sent == 0)
    println("All checks passed.")
}

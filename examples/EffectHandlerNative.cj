// Cangjie 1.2.1, stdx.effect, --experimental --enable-eh.
// File names are numeric: slot 1 means 01.jpg. All writes are in memory.
import std.collection.ArrayList
import std.env.getStdIn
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

class Exists <: Command<Bool> {
    Exists(public let id: Int64) {}
}

class Save <: Command<Unit> {
    Save(public let id: Int64, public let photo: String) {}
}

class Conflict <: Command<Bool> {
    Conflict(public let photo: String, public let dest: Int64) {}
}

func importOne(id: Int64, photo: String): Unit {
    var dest = id
    while (perform Exists(dest)) { dest++ }
    if (dest != id) {
        let keep = perform Conflict(photo, dest)
        if (!keep) { return }
    }
    perform Save(dest, photo)
}

func importAll(catFirst!: Bool = false): Unit {
    if (catFirst) {
        importOne(2, "Cat")
        importOne(1, "Sea")
    } else {
        importOne(1, "Sea")
        importOne(2, "Cat")
    }
}

// Three usable slots suffice for this fixed batch. Slot zero is unused.
class Album {
    private let slots = ["-", "Mountain", "-", "-"]

    func exists(id: Int64): Bool { slots[id] != "-" }

    func save(id: Int64, photo: String): Unit {
        requireTrue(!exists(id))
        slots[id] = photo
    }

    func snapshot(): Album {
        let draft = Album()
        for (i in 1..slots.size) { draft.slots[i] = slots[i] }
        draft
    }

    func find(photo: String): Int64 {
        for (id in 1..slots.size) {
            if (slots[id] == photo) { return id }
        }
        0
    }

    func contents(): String {
        slots[1] + ", " + slots[2] + ", " + slots[3]
    }
}

// Unmatched Conflict requests pass out to the caller's handler.
func withAlbum(album: Album, catFirst!: Bool = false): Unit {
    try {
        importAll(catFirst: catFirst)
    } handle (q: Exists) {
        resume with album.exists(q.id)
    } handle (w: Save) {
        album.save(w.id, w.photo)
        resume with ()
    }
}

func skipAll(album: Album): Bool {
    try {
        withAlbum(album)
        true
    } handle (_: Conflict) {
        resume with false
    }
}

func cancelOnCat(album: Album): Bool {
    try {
        withAlbum(album)
        true
    } handle (q: Conflict) {
        if (q.photo == "Cat") {
            false
        } else {
            resume with true
        }
    }
}

func keepAll(album: Album): Bool {
    try {
        withAlbum(album)
        true
    } handle (_: Conflict) {
        resume with true
    }
}

// Publish the draft only if the whole batch finished.
func staged(original: Album, run: (Album) -> Bool): Album {
    let draft = original.snapshot()
    if (run(draft)) { return draft }
    original
}

enum Step {
    | Done(Album)
    | Need(Conflict, (Bool) -> Step)
}

class Script {
    private var index: Int64 = 0
    Script(private let answers: Array<Bool>) {}

    func hasNext(): Bool { index < answers.size }

    func next(): Bool {
        let answer = answers[index]
        index++
        answer
    }
}

func append(plan: Array<Bool>, answer: Bool): Array<Bool> {
    Array<Bool>(plan.size + 1, { i =>
        if (i < plan.size) { plan[i] } else { answer }
    })
}

// Each run has a new album and a new cursor over the previous answers.
// The saved function replays a prefix. It never reuses a native continuation.
func probe(plan: Array<Bool>, catFirst!: Bool = false): Step {
    let draft = Album()
    let script = Script(plan)
    try {
        withAlbum(draft, catFirst: catFirst)
        requireTrue(!script.hasNext())
        Done(draft)
    } handle (q: Conflict) {
        if (script.hasNext()) {
            resume with script.next()
        } else {
            Need(q, { answer =>
                probe(append(plan, answer), catFirst: catFirst)
            })
        }
    }
}

func visit(step: Step): Unit {
    match (step) {
        case Done(album) => println(album.contents())
        case Need(_, k) =>
            visit(k(false))
            visit(k(true))
    }
}

// With two incoming files, any feasible plan renames at most two.
let impossible: Int64 = 3

func cost(album: Album): Int64 {
    let sea = album.find("Sea")
    let cat = album.find("Cat")
    if (album.find("Mountain") == 0 || sea == 0 || cat == 0) {
        return impossible
    }
    var changes: Int64 = 0
    if (sea != 1) { changes++ }
    if (cat != 2) { changes++ }
    changes
}

func countComplete(step: Step): Int64 {
    match (step) {
        case Done(album) => if (cost(album) < impossible) { 1 } else { 0 }
        case Need(_, k) => countComplete(k(false)) + countComplete(k(true))
    }
}

func lower(a: Int64, b: Int64): Int64 {
    if (a < b) { a } else { b }
}

func minCost(step: Step): Int64 {
    match (step) {
        case Done(album) => cost(album)
        case Need(_, k) => lower(minCost(k(false)), minCost(k(true)))
    }
}

func recommend(forward: Int64, backward: Int64): String {
    if (lower(forward, backward) == impossible) { return "Neither" }
    if (forward == backward) { return "Either" }
    if (forward < backward) { "Sea first" } else { "Cat first" }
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

func requireTrue(ok: Bool): Unit {
    if (!ok) { throw Exception("Check failed") }
}

func expectDone(step: Step, contents: String): Unit {
    match (step) {
        case Done(album) => requireTrue(album.contents() == contents)
        case Need(_, _) => throw Exception("Unexpected question")
    }
}

func checkBack(root: Step): Unit {
    match (root) {
        case Done(_) => throw Exception("Expected a question about Sea")
        case Need(first, k) =>
            requireTrue(first.photo == "Sea" && first.dest == 2)
            match (k(true)) {
                case Done(_) => throw Exception("Expected a question about Cat")
                case Need(second, next) =>
                    requireTrue(second.photo == "Cat" && second.dest == 3)
                    expectDone(next(false), "Mountain, Sea, -")
                    expectDone(next(true), "Mountain, Sea, Cat")
                    // Go back, change the first answer, then revisit the old branch.
                    expectDone(k(false), "Mountain, Cat, -")
                    expectDone(next(true), "Mountain, Sea, Cat")
            }
    }
}

main(args: Array<String>) {
    if (args.size > 0) { return play(args) }
    println("Addition:")
    println(endHere())
    println(resumeHere())
    requireTrue(endHere() == 2 && resumeHere() == 12)
    let skipped = Album()
    requireTrue(skipAll(skipped))
    println("Skip conflicts: " + skipped.contents())
    requireTrue(skipped.contents() == "Mountain, Cat, -")

    let direct = Album()
    requireTrue(!cancelOnCat(direct))
    println("Cancel after direct save: " + direct.contents())
    requireTrue(direct.contents() == "Mountain, Sea, -")

    let original = Album()
    let cancelled = staged(original, cancelOnCat)
    println("Cancel in draft: " + cancelled.contents())
    requireTrue(cancelled.contents() == "Mountain, -, -")
    let accepted = staged(original, keepAll)
    println("Accept draft: " + accepted.contents())
    requireTrue(accepted.contents() == "Mountain, Sea, Cat")
    requireTrue(original.contents() == "Mountain, -, -")

    let root = probe([])
    checkBack(root)
    println("All finished albums:")
    visit(root)

    let reversed = probe([], catFirst: true)
    println("Reversed batch:")
    visit(reversed)
    let count = countComplete(root)
    println("Plans keeping all photos (Sea first):")
    println(count)
    requireTrue(count == 1)
    requireTrue(countComplete(reversed) == 1)
    expectDone(probe([false], catFirst: true), "Mountain, Cat, -")
    expectDone(probe([true], catFirst: true), "Mountain, Cat, Sea")

    let forward = minCost(root)
    let backward = minCost(reversed)
    println("Minimum renames (Sea first, Cat first):")
    println(forward)
    println(backward)
    println("Recommended: " + recommend(forward, backward))
    requireTrue(forward == 2 && backward == 1)
    requireTrue(recommend(forward, backward) == "Cat first")
    requireTrue(recommend(1, 1) == "Either")
    requireTrue(recommend(impossible, impossible) == "Neither")
    requireTrue(cost(skipped) == impossible && cost(direct) == impossible)

    println("Preview:")
    let sent = previewAll()
    println(sent)
    requireTrue(sent == 0)
    let untouched = Album()
    requireTrue(!cancelAll(untouched))
    requireTrue(untouched.contents() == "Mountain, -, -")
    println("All checks passed.")
}

func cancelAll(album: Album): Bool {
    try {
        withAlbum(album)
        true
    } handle (_: Conflict) {
        false
    }
}

// Each saved Need is a question the user can revisit, not a native stack.
func play(args: Array<String>): Unit {
    let catFirst = args.size == 2 && args[1] == "--cat-first"
    if (args[0] != "--play" || (args.size != 1 && !catFirst)) {
        println("Usage: native --play [--cat-first]")
        return
    }
    let order = if (catFirst) { "Cat, Sea" } else { "Sea, Cat" }
    var live = Album()
    println("In-memory album: 01.jpg = Mountain")
    println("Incoming: 01.jpg = Sea, 02.jpg = Cat. Order: " + order)
    println("Preview slots: 01.jpg, 02.jpg, 03.jpg. A dash means empty.")
    let history = ArrayList<Step>()
    var current = probe([], catFirst: catFirst)
    while (true) {
        match (current) {
            case Need(q, _) =>
                println("Name taken. Save ${q.photo} as 0${q.dest}.jpg? [save/skip/back/cancel]")
            case Done(album) =>
                println("Preview: " + album.contents() + " [accept/back/cancel]")
        }
        let action = (getStdIn().readln() ?? "cancel").trimAscii()
        if (action == "cancel") {
            println("Cancelled. Original: " + live.contents())
            return
        }
        if (action == "back") {
            if (history.isEmpty()) {
                println("Already at the first question.")
            } else {
                current = history.remove(at: history.size - 1)
            }
            continue
        }
        match (current) {
            case Need(_, k) =>
                if (action == "save" || action == "skip") {
                    history.add(current)
                    current = k(action == "save")
                } else {
                    println("Choose save, skip, back or cancel.")
                }
            case Done(album) =>
                if (action == "accept") {
                    live = album
                    println("Accepted: " + live.contents())
                    return
                }
                println("Choose accept, back or cancel.")
        }
    }
}

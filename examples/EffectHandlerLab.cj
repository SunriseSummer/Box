// A portable counterpart without stdx.effect or replay.
// Each closure captures the remaining batch and an independent album.
// Compile this file separately: cjc EffectHandlerLab.cj -o lab

type Photo = (Int64, String)
type Slots = Array<String>

enum Step {
    | Done(Slots)
    | Need(String, Int64, (Bool) -> Step)
}

// Leave the input untouched so two calls to k see the same starting point.
func saved(slots: Slots, id: Int64, photo: String): Slots {
    if (slots[id] != "-") { throw Exception("Overwrite") }
    Slots(slots.size, { i => if (i == id) { photo } else { slots[i] } })
}

func walk(batch: Array<Photo>, pos: Int64, slots: Slots): Step {
    if (pos == batch.size) { return Done(slots) }
    let (id, photo) = batch[pos]
    if (slots[id] == "-") {
        return walk(batch, pos + 1, saved(slots, id, photo))
    }
    var candidate = id + 1
    while (slots[candidate] != "-") { candidate++ }
    let dest = candidate
    Need(photo, dest, { keep =>
        let next = if (keep) {
            saved(slots, dest, photo)
        } else { slots }
        walk(batch, pos + 1, next)
    })
}

func visit(step: Step): Int64 {
    match (step) {
        case Done(s) =>
            println(s[1] + ", " + s[2] + ", " + s[3])
            1
        case Need(_, _, k) => visit(k(false)) + visit(k(true))
    }
}

main() {
    let sea: Photo = (1, "Sea")
    let cat: Photo = (2, "Cat")
    let original = ["-", "Mountain", "-", "-"]
    println("All finished albums:")
    let forward = walk([sea, cat], 0, original)
    if (visit(forward) != 3) { throw Exception("Expected three plans") }
    println("Reversed batch:")
    let backward = walk([cat, sea], 0, original)
    match (backward) {
        case Need(name, dest, _) =>
            if (name != "Sea" || dest != 3) { throw Exception("Wrong conflict") }
        case Done(_) => throw Exception("Missing conflict")
    }
    if (visit(backward) != 2) { throw Exception("Expected two plans") }
    if (original[2] != "-" || original[3] != "-") {
        throw Exception("Original changed")
    }
    println("All checks passed.")
}

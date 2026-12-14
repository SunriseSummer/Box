package cube

func period(m: Move): Int64 {
    let cube = Cube()
    var n = 0
    do {
        cube.play(m)
        n++
    } while (!cube.solved())
    return n
}

main() {
    let tree = Then(Then(F, F), Then(R, R))
    println(steps(tree))
    let a = F * F * R * R
    let b = F * R
    println(tape(a, false))
    println(tape(b, false))
    let wrong = b * Undo(F) * Undo(R)
    let right = b * Undo(b)
    let check = Cube()
    check.play(wrong)
    println("FRfr: ${check.solved()}")
    let test = Cube()
    test.play(right)
    println("FRrf: ${test.solved()}")

    let first = spawn { period(a) }
    let second = spawn { period(b) }
    println(first.get())
    println(second.get())

    let challenge = F * F * R
    println("FFR: ${period(challenge)}")

    readKeys()
    checkAlias()
    let demo = Cube()
    demo.play(a)

    trace(a, 6)
    trace(b, 105)
    trace(wrong, 1)
    trace(right, 1)
    trace(challenge, 1)
}

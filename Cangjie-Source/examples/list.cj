main() {
    let moves = ["F", "F", "R", "R"]
    println(moves[0])
    var count = 0
    for (m in moves) {
        if (m == "F") { count++ }
    }
    println(count)
}

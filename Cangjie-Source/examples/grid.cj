main() {
    let turn = { i: Int64, j: Int64 =>
        (j, 2 - i)
    }
    let (row, col) = turn(1, 0)
    println("(${row}, ${col})")
    for (i in 0..3) {
        for (j in 0..3) {
            let (u, v) = turn(i, j)
            println("${i},${j} -> ${u},${v}")
        }
    }
}

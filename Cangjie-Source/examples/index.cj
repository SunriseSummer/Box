func tile(i: Int64, j: Int64): Int64 {
    i * 3 + j + 1
}

main() {
    for (i in 0..3) {
        for (j in 0..3) {
            println(tile(i, j))
        }
    }
}

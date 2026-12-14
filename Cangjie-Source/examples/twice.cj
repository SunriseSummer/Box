type Point = (Int64, Int64)

func twice(f: (Int64, Int64) -> Point): Point {
    let (i, j) = f(1, 0)
    f(i, j)
}

main() {
    let turn = { i: Int64, j: Int64 =>
        (j, 2 - i)
    }
    let (r, c) = twice(turn)
    println("(${r}, ${c})")
}

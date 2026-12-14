struct Cell {
    Cell(let row: Int64, let col: Int64) {}

    func turn(): Cell {
        Cell(col, 2 - row)
    }
}

main() {
    let a = Cell(1, 0)
    let b = a.turn()
    println("(${a.row}, ${a.col})")
    println("(${b.row}, ${b.col})")
}

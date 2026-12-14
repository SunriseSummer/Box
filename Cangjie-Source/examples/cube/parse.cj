package cube

func parse(ch: Rune): ?Move {
    match (ch) {
        case r'F' => Some(F)
        case r'R' => Some(R)
        case _ => None
    }
}

func readKeys() {
    for (key in [r'F', r'?']) {
        match (parse(key)) {
            case Some(m) => println(steps(m))
            case None => println("Invalid")
        }
    }
}

func checkAlias() {
    let first = Cube()
    let alias = first
    alias.play(F)
    println(first.solved())
    let other = Cube()
    println(other.solved())
}

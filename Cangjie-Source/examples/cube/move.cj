package cube

enum Move {
    F | R
    | Then(Move, Move)
    | Undo(Move)
}

func steps(m: Move): Int64 {
    match (m) {
        case F => 1
        case R => 1
        case Then(a, b) => steps(a) + steps(b)
        case Undo(x) => steps(x)
    }
}

extend Move {
    public operator func *(next: Move): Move {
        Then(this, next)
    }
}

// 大写表示顺时针，小写表示逆时针。撤销组合时，反转次序也反转方向。
func tape(m: Move, back: Bool): String {
    match (m) {
        case F => if (back) { "f" } else { "F" }
        case R => if (back) { "r" } else { "R" }
        case Undo(x) => tape(x, !back)
        case Then(a, b) =>
            let (x, y) = if (back) { (b, a) } else { (a, b) }
            tape(x, back) + tape(y, back)
    }
}

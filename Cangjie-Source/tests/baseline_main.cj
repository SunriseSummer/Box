package cube
main() {
    for ((s, n) in [("FFRR", 6), ("FR", 105), ("FRfr", 1), ("FRrf", 1), ("FFR", 1)]) {
        let cube = Cube()
        cube.print()
        for (_ in 0..n) {
            for (c in s.toRuneArray()) {
                let a = match (c) {
                    case r'R' => R
                    case r'F' => F
                    case r'r' => I(R)
                    case _ => I(F)
                }
                cube.apply(a, record: true)
            }
        }
    }
}

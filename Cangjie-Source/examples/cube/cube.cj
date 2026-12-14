// Adapted from Examples/Cube by 刘俊杰, supplied with the project.
package cube
import std.collection.*

type Face = Int64
const FRONT = 0
const RIGHT = 1
const U = 2
const B = 3
const L = 4
const D = 5

class Cube {
    public let data = HashMap<Face, Matrix>()
    private static let permutation = HashMap<Face, Permutation>()

    public init() {
        for (face in 0..6) { data[face] = Matrix.create(face) }
    }

    static init() {
        // 每个面顺时针转动 90 度时，相邻四面的置换关系
        permutation[FRONT] = [(L, 2.c), (U, -2.r), (RIGHT, 0.c), (D, -0.r)]
        permutation[B] = [(L, -0.c), (D, 2.r), (RIGHT, -2.c), (U, 0.r)]
        permutation[L] = [(U, 0.c), (FRONT, 0.c), (D, 0.c), (B, 0.c)]
        permutation[RIGHT] = [(B, 2.c), (D, 2.c), (FRONT, 2.c), (U, 2.c)]
        permutation[U] = [(L, 0.r), (B, -2.r), (RIGHT, -0.r), (FRONT, 0.r)]
        permutation[D] = [(RIGHT, 2.r), (B, -0.r), (L, -2.r), (FRONT, 2.r)]
    }

    // 对指定面上的矩阵旋转 90 度，inverse = true 代表逆时针方向
    // 此操作不影响其他面，要配合邻边置换操作才能完成魔方的实际转动
    private func rotate(face: Face, inverse: Bool) {
        const N = 3
        let matrix = Matrix.create(face)
        let map = if (inverse) {
            { i: Int64, j: Int64 => (N - 1 - j, i) }
        } else {
            { i: Int64, j: Int64 => (j, N - 1 - i) }
        }
        for (i in 0..N) {
            for (j in 0..N) {
                let (u, v) = map(i, j)
                matrix[u][v] = data[face][i][j]
            }
        }
        data[face] = matrix
    }

    // 实现各面行/列之间的置换操作，输入是一个置换序列
    private func permute(perm: Permutation, inverse: Bool) {
        let p = if (inverse) { perm.inverse() } else { perm.clone() }
        p.reverse()
        var (lastFace, lastIndex) = p[0]
        let vector = data[lastFace][lastIndex]
        for (i in 1..p.size) {
            let (face, index) = p[i]
            data[lastFace].set(lastIndex, data[face][index])
            (lastFace, lastIndex) = (face, index)
        }
        data[lastFace].set(lastIndex, vector)
    }


    func play(m: Move) {
        for (ch in tape(m, false).toRuneArray()) {
            let face = if (ch == r'F' || ch == r'f') { FRONT } else { RIGHT }
            let inv = ch == r'f' || ch == r'r'
            rotate(face, inv)
            permute(permutation[face], inv)
        }
    }

    func solved(): Bool {
        for (face in 0..6) {
            for (k in 0..9) {
                let (f, id) = data[face][k / 3][k % 3]
                if (f != face || id != k + 1) { return false }
            }
        }
        true
    }

    func state(): String {
        var out = ""
        for (face in 0..6) {
            for (row in data[face]) {
                for ((f, id) in row) {
                    out += " ${9 * f + id - 1}"
                }
            }
        }
        out
    }
}

// 将每步后的 54 张贴纸输出给动画引擎。
func trace(m: Move, cycles: Int64) {
    let cube = Cube()
    let seq = tape(m, false)
    println("BEGIN ${seq}")
    println("=${cube.state()}")
    for (_ in 0..cycles) {
        for (ch in seq.toRuneArray()) {
            let action = match (ch) {
                case r'F' => F
                case r'R' => R
                case r'f' => Undo(F)
                case _ => Undo(R)
            }
            cube.play(action)
            println("${ch}${cube.state()}")
        }
    }
}


/// What one level asks for.
public struct Level: Sendable {
    /// Layers of cracked stone under each cell, rows from the top down. 0 means bare floor.
    public var tiles: [[Int]]
    public var keystones: [(column: Int, row: Int)]
    /// How long the workers wait without a single broken tile, in seconds.
    public var patience: Float
    /// How many seconds of patience every broken tile gives back.
    public var grace: Float = 1.8
    public var seed: UInt64

    public init(tiles: [[Int]], keystones: [(column: Int, row: Int)], patience: Float, seed: UInt64) {
        self.tiles = tiles
        self.keystones = keystones
        self.patience = patience
        self.seed = seed
    }

    public init(rows: [String], keystones: [(column: Int, row: Int)], patience: Float, seed: UInt64) {
        let tiles = rows.map { $0.map { $0 == "#" ? 1 : $0 == "@" ? 2 : 0 } }
        self.init(tiles: tiles, keystones: keystones, patience: patience, seed: seed)
    }

    public static let preview = Level(
        rows: ["........", ".######.", "########", "########", "########", "########", ".######.", "..####.."],
        keystones: [(2, 6), (5, 7)], patience: 150, seed: 20_261_224)
}

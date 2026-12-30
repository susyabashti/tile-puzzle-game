import Foundation
import Metal

/// How much memory the game takes just now, for measuring runs.
enum Footprint {
    /// All of it, as the system counts it when it decides whom to stop, in bytes.
    static var whole: Int {
        var info = task_vm_info_data_t(), n = mach_msg_type_number_t(MemoryLayout<task_vm_info_data_t>.size / MemoryLayout<integer_t>.size)
        let result = withUnsafeMutablePointer(to: &info) { p in
            p.withMemoryRebound(to: integer_t.self, capacity: Int(n)) { task_info(mach_task_self_, task_flavor_t(TASK_VM_INFO), $0, &n) }
        }
        return result == KERN_SUCCESS ? Int(info.phys_footprint) : 0
    }
    static func report(_ when: String, _ device: MTLDevice) {
        print(String(format: "memory %@: %d MB, %d MB of it for the graphics chip", when, whole >> 20, device.currentAllocatedSize >> 20))
        fflush(stdout)
    }
}

// Loaded into the game before it starts (DYLD_INSERT_LIBRARIES), so that chance falls the same way in every run and two builds
// can be compared picture by picture. Swift takes all its random numbers from arc4random_buf.
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

// The game plays on the main thread. All others, and everything before the game begins, have dice of their own. (No thread-local
// variable: the system rolls dice before those work.)
static pthread_t player;
static uint64_t played, other;
__attribute__((constructor)) static void begin(void) { player = pthread_self(); }

static void loaded(void *to, size_t size) {
    uint64_t *state = player && pthread_equal(pthread_self(), player) ? &played : &other;
    for (uint8_t *at = to; size > 0;) {
        uint64_t z = *state += 0x9E3779B97F4A7C15;
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EB;
        z ^= z >> 31;
        size_t n = size < 8 ? size : 8;
        memcpy(at, &z, n);
        at += n;
        size -= n;
    }
}

__attribute__((used, section("__DATA,__interpose"))) static const struct {
    const void *mine, *theirs;
} swap = {loaded, arc4random_buf};

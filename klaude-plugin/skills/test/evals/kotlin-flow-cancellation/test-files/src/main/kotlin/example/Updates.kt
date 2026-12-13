package example

import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow

fun updates(onClosed: () -> Unit): Flow<String> = flow {
    try {
        emit("loading")
        delay(1_000)
        emit("ready")
    } finally {
        onClosed()
    }
}

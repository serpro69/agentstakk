package example

import java.io.IOException
import kotlin.coroutines.cancellation.CancellationException

val cachedRead: suspend () -> String = { "  Inbox  " }
val offlineRead: suspend () -> String = { throw IOException("Connection lost") }
val cancelledRead: suspend () -> String = { throw CancellationException("Request cancelled") }
val brokenRead: suspend () -> String = { error("Reader not initialized") }

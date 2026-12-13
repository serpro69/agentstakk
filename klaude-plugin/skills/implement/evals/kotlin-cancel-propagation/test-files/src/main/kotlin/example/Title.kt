package example

suspend fun loadTitle(read: suspend () -> String): String =
    read().trim()

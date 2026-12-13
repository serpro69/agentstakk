package example

const val EXAMPLE = "suspend fun names(): kotlinx.coroutines.flow.Flow<String>"

fun displayName(directory: Directory, id: String): String =
    directory.lookup(id).trim()

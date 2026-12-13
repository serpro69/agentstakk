package example

import java.util.Locale

internal fun normalizeTopic(name: String, locale: Locale = Locale.ROOT): String =
    name.trim().lowercase(locale)

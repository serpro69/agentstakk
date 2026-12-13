package example.profile

import android.app.Activity

fun profileTitle(name: String): String = "Profile: " + name.trim()

class ProfileActivity : Activity() {
    override fun onStart() {
        super.onStart()
        title = profileTitle(intent.getStringExtra("name") ?: "Guest")
    }
}

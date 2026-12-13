package example

import android.os.Bundle
import android.view.LayoutInflater
import android.view.View
import android.view.ViewGroup
import android.widget.TextView
import androidx.fragment.app.Fragment
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.collect
import kotlinx.coroutines.launch

class ProfileFragment : Fragment() {
    private val names = MutableStateFlow("Guest")

    fun updateName(name: String) {
        names.value = name
    }

    override fun onCreateView(
        inflater: LayoutInflater,
        container: ViewGroup?,
        savedInstanceState: Bundle?
    ): View = TextView(inflater.context)

    override fun onStart() {
        super.onStart()
        val label = requireView() as TextView
        viewLifecycleOwner.lifecycleScope.launch {
            names.collect { label.text = it }
        }
    }
}

Certainly! Below is the Java code for the `MainActivity` class, assuming you want a simple "Hello World" application.

package com.example;

import android.os.Bundle;
import androidx.appcompat.app.AppCompatActivity;

public class MainActivity extends AppCompatActivity {

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        // Example of displaying text on the screen
        System.out.println("Hello World!");
    }
}

### Explanation:
- The `MainActivity` class extends `AppCompatActivity`, which is a base activity provided by Android for activities.
- The `onCreate` method is called when the activity is first created. It sets the content view to the layout defined in `activity_main.xml`.
- Inside `onCreate`, I've added a simple `System.out.println("Hello World!");` statement to demonstrate displaying text on the console, although this isn't typically used for displaying output directly in an Android app.
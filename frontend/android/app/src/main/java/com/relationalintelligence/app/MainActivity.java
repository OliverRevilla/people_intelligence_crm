package com.relationalintelligence.app;

import android.Manifest;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import androidx.activity.EdgeToEdge;
import com.getcapacitor.BridgeActivity;
import com.relationalintelligence.app.contacts.ContactsPlugin;

public class MainActivity extends BridgeActivity {

    public MainActivity() {
        registerPlugin(ContactsPlugin.class);
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        EdgeToEdge.enable(this);
        boolean needsLocalNetwork = Build.VERSION.SDK_INT >= 37
                && checkSelfPermission(Manifest.permission.ACCESS_LOCAL_NETWORK) != PackageManager.PERMISSION_GRANTED;
        boolean needsContacts = checkSelfPermission(Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED;
        if (needsLocalNetwork || needsContacts) {
            if (needsLocalNetwork && needsContacts) {
                requestPermissions(new String[] { Manifest.permission.ACCESS_LOCAL_NETWORK, Manifest.permission.READ_CONTACTS }, 1001);
            } else if (needsLocalNetwork) {
                requestPermissions(new String[] { Manifest.permission.ACCESS_LOCAL_NETWORK }, 1001);
            } else {
                requestPermissions(new String[] { Manifest.permission.READ_CONTACTS }, 1002);
            }
        }
    }
}

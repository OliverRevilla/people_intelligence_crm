package com.relationalintelligence.app.contacts;

import android.Manifest;
import android.app.Activity;
import android.content.pm.PackageManager;
import android.database.Cursor;
import android.provider.ContactsContract;
import android.content.Intent;

import androidx.annotation.NonNull;

import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import androidx.activity.result.ActivityResult;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

import java.util.LinkedHashMap;
import java.util.Map;

@CapacitorPlugin(name = "Contacts", permissions = {
        @Permission(alias = "contacts", strings = { Manifest.permission.READ_CONTACTS })
})
public class ContactsPlugin extends Plugin {
    private static final int PICK_CONTACT_REQUEST = 2001;
    @PluginMethod
    public void requestPermission(PluginCall call) {
        if (getContext().checkSelfPermission(Manifest.permission.READ_CONTACTS) == PackageManager.PERMISSION_GRANTED) {
            JSObject result = new JSObject();
            result.put("granted", true);
            call.resolve(result);
            return;
        }
        requestPermissionForAlias("contacts", call, "contactsPermissionCallback");
    }

    @PermissionCallback
    public void contactsPermissionCallback(PluginCall call) {
        if (getContext().checkSelfPermission(Manifest.permission.READ_CONTACTS) == PackageManager.PERMISSION_GRANTED) {
            JSObject result = new JSObject();
            result.put("granted", true);
            call.resolve(result);
        } else {
            call.reject("Permiso de contactos denegado");
        }
    }

    @PluginMethod
    public void importContacts(PluginCall call) {
        if (getContext().checkSelfPermission(Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED) {
            call.reject("Permiso de contactos no concedido");
            return;
        }
        Map<String, JSObject> contacts = new LinkedHashMap<>();
        String[] projection = { ContactsContract.Contacts._ID, ContactsContract.Contacts.DISPLAY_NAME };
        try (Cursor cursor = getContext().getContentResolver().query(
                ContactsContract.Contacts.CONTENT_URI, projection, null, null,
                ContactsContract.Contacts.DISPLAY_NAME + " COLLATE NOCASE ASC")) {
            if (cursor != null) {
                int idIndex = cursor.getColumnIndex(ContactsContract.Contacts._ID);
                int nameIndex = cursor.getColumnIndex(ContactsContract.Contacts.DISPLAY_NAME);
                while (cursor.moveToNext()) {
                    String id = cursor.getString(idIndex);
                    String name = cursor.getString(nameIndex);
                    if (name == null || name.trim().isEmpty()) continue;
                    JSObject item = new JSObject();
                    item.put("name", name.trim());
                    item.put("phones", new JSArray());
                    item.put("emails", new JSArray());
                    readData(id, item);
                    contacts.put(name.trim().toLowerCase(), item);
                }
            }
        }
        JSObject result = new JSObject();
        result.put("contacts", new JSArray(contacts.values()));
        call.resolve(result);
    }

    @PluginMethod
    public void pickContact(PluginCall call) {
        Intent intent = new Intent(Intent.ACTION_PICK, ContactsContract.Contacts.CONTENT_URI);
        startActivityForResult(call, intent, "pickContactResult");
    }

    @ActivityCallback
    private void pickContactResult(PluginCall call, ActivityResult result) {
        if (result.getResultCode() != Activity.RESULT_OK || result.getData() == null) {
            JSObject ret = new JSObject(); ret.put("contact", null); call.resolve(ret); return;
        }
        String id = result.getData().getData().getLastPathSegment();
        Cursor cursor = getContext().getContentResolver().query(ContactsContract.Contacts.CONTENT_URI, new String[]{ContactsContract.Contacts.DISPLAY_NAME}, ContactsContract.Contacts._ID + "=?", new String[]{id}, null);
        JSObject contact = new JSObject();
        if (cursor != null && cursor.moveToFirst()) { contact.put("name", cursor.getString(0)); cursor.close(); readData(id, contact); }
        JSObject ret = new JSObject(); ret.put("contact", contact); call.resolve(ret);
    }

    private void readData(String contactId, JSObject item) {
        String[] projection = { ContactsContract.Data.MIMETYPE, ContactsContract.Data.DATA1 };
        String selection = ContactsContract.Data.CONTACT_ID + "=?";
        try (Cursor cursor = getContext().getContentResolver().query(
                ContactsContract.Data.CONTENT_URI, projection, selection, new String[]{contactId}, null)) {
            if (cursor == null) return;
            JSArray phones = new JSArray();
            JSArray emails = new JSArray();
            while (cursor.moveToNext()) {
                String mime = cursor.getString(0);
                String value = cursor.getString(1);
                if (value == null || value.trim().isEmpty()) continue;
                if (ContactsContract.CommonDataKinds.Phone.CONTENT_ITEM_TYPE.equals(mime)) phones.put(value.trim());
                if (ContactsContract.CommonDataKinds.Email.CONTENT_ITEM_TYPE.equals(mime)) emails.put(value.trim());
            }
            item.put("phones", phones);
            item.put("emails", emails);
        }
    }
}

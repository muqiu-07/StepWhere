package com.stepwhere.app;

import android.content.pm.PackageInfo;
import android.graphics.Color;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.ValueCallback;
import android.webkit.WebView;
import android.widget.TextView;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        final WebView webView = getBridge().getWebView();
        final TextView diag = new TextView(this);
        diag.setTextColor(Color.parseColor("#1b2430"));
        diag.setBackgroundColor(Color.parseColor("#fff4c2"));
        diag.setTextSize(11f);
        diag.setPadding(24, 24, 24, 24);
        diag.setText("StepWhere 诊断：等待页面加载…");
        diag.setVisibility(View.GONE);
        addContentView(diag, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));

        final Handler handler = new Handler(Looper.getMainLooper());
        handler.postDelayed(new Runnable() {
            @Override
            public void run() {
                final String pkgInfo = describeWebViewPackage();
                String base = "StepWhere 诊断 v" + appVersion()
                        + "\n" + pkgInfo
                        + "\nurl=" + (webView == null ? "null" : webView.getUrl())
                        + " progress=" + (webView == null ? -1 : webView.getProgress())
                        + " contentH=" + (webView == null ? -1 : webView.getContentHeight())
                        + " vis=" + (webView == null ? -1 : webView.getVisibility())
                        + " size=" + (webView == null ? "-" : webView.getWidth() + "x" + webView.getHeight());
                diag.setVisibility(View.VISIBLE);
                diag.setText(base + "\nstate=evaluate pending");
                if (webView == null) {
                    return;
                }
                String js = "(function(){try{var r=document.getElementById('app');var n=r?r.children.length:-1;if(n>0)return 'OK';return 'FAIL href='+location.href+' ready='+document.readyState+' children='+n+' boot='+(window.__swBootError||'')+' body='+((document.body&&document.body.innerText)||'').slice(0,80);}catch(e){return 'JSERR '+e.message;}})()";
                final String finalBase = base;
                webView.evaluateJavascript(js, new ValueCallback<String>() {
                    @Override
                    public void onReceiveValue(String value) {
                        boolean ok = value != null && value.contains("OK") && !value.contains("FAIL");
                        if (ok) {
                            diag.setVisibility(View.GONE);
                            return;
                        }
                        diag.setVisibility(View.VISIBLE);
                        diag.setText(finalBase + "\nstate=" + value);
                    }
                });
            }
        }, 6000);
    }

    private String appVersion() {
        try {
            PackageInfo info = getPackageManager().getPackageInfo(getPackageName(), 0);
            return info.versionName + "(" + info.versionCode + ")";
        } catch (Throwable t) {
            return "?";
        }
    }

    private String describeWebViewPackage() {
        try {
            PackageInfo info = WebView.getCurrentWebViewPackage();
            if (info == null) {
                return "webviewPkg=null";
            }
            return "webviewPkg=" + info.packageName + " version=" + info.versionName;
        } catch (Throwable t) {
            return "webviewPkg=err:" + t.getClass().getSimpleName();
        }
    }
}

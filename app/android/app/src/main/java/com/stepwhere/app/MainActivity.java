package com.stepwhere.app;

import android.content.pm.PackageInfo;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.TextView;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {

    private final StringBuilder events = new StringBuilder();
    private final StringBuilder miniResult = new StringBuilder("mini=pending");
    private volatile String stateText = "state=evaluate pending";
    private volatile boolean pageOk = false;
    private TextView diag;

    private void ev(String s) {
        synchronized (events) {
            if (events.length() > 0) {
                events.append(", ");
            }
            events.append(s);
            if (events.length() > 360) {
                events.delete(0, events.length() - 360);
            }
        }
    }

    private String evText() {
        synchronized (events) {
            return events.toString();
        }
    }

    @Override
    public void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        final WebView webView = getBridge() == null ? null : getBridge().getWebView();

        diag = new TextView(this);
        diag.setTextColor(Color.parseColor("#1b2430"));
        diag.setBackgroundColor(Color.parseColor("#fff4c2"));
        diag.setTextSize(10f);
        diag.setPadding(18, 18, 18, 18);
        diag.setText("StepWhere 诊断：等待页面加载…");
        addContentView(diag, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT));

        if (webView != null && Build.VERSION.SDK_INT >= 26) {
            final WebViewClient orig = webView.getWebViewClient();
            webView.setWebViewClient(new WebViewClient() {
                @Override
                public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                    WebResourceResponse resp = orig != null ? orig.shouldInterceptRequest(view, request) : null;
                    try {
                        if (request != null && request.isForMainFrame()) {
                            ev("int=" + (resp == null ? "null" : String.valueOf(resp.getStatusCode())));
                        }
                    } catch (Throwable t) {
                        ev("int=err");
                    }
                    return resp;
                }

                @Override
                public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                    return orig != null ? orig.shouldOverrideUrlLoading(view, request) : super.shouldOverrideUrlLoading(view, request);
                }

                @Override
                public void onPageStarted(WebView view, String url, Bitmap favicon) {
                    ev("start");
                    if (orig != null) {
                        orig.onPageStarted(view, url, favicon);
                    }
                }

                @Override
                public void onPageFinished(WebView view, String url) {
                    ev("fin");
                    if (orig != null) {
                        orig.onPageFinished(view, url);
                    }
                }

                @Override
                public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                    String tag = (request != null && request.isForMainFrame()) ? "(main)" : "";
                    ev("err=" + (error == null ? "?" : error.getErrorCode()) + tag);
                    if (orig != null) {
                        orig.onReceivedError(view, request, error);
                    }
                }

                @Override
                public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse errorResponse) {
                    String tag = (request != null && request.isForMainFrame()) ? "(main)" : "";
                    ev("http=" + (errorResponse == null ? "?" : errorResponse.getStatusCode()) + tag);
                    if (orig != null) {
                        orig.onReceivedHttpError(view, request, errorResponse);
                    }
                }

                @Override
                public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                    ev("GONE crash=" + (detail != null && detail.didCrash()));
                    if (orig != null) {
                        return orig.onRenderProcessGone(view, detail);
                    }
                    return true;
                }
            });
        } else if (webView == null) {
            ev("webView=null");
        }

        final Handler handler = new Handler(Looper.getMainLooper());

        handler.postDelayed(new Runnable() {
            @Override
            public void run() {
                render(webView);
                if (webView == null) {
                    return;
                }
                String js = "(function(){try{var r=document.getElementById('app');var n=r?r.children.length:-1;if(n>0)return 'OK';return 'FAIL href='+location.href+' ready='+document.readyState+' children='+n+' boot='+(window.__swBootError||'');}catch(e){return 'JSERR '+e.message;}})()";
                webView.evaluateJavascript(js, new ValueCallback<String>() {
                    @Override
                    public void onReceiveValue(String value) {
                        boolean ok = value != null && value.contains("OK") && !value.contains("FAIL");
                        if (ok) {
                            pageOk = true;
                            diag.setVisibility(View.GONE);
                            return;
                        }
                        stateText = "state=" + value;
                        render(webView);
                    }
                });
                runMiniTest();
            }
        }, 6000);

        handler.postDelayed(new Runnable() {
            @Override
            public void run() {
                render(webView);
            }
        }, 9500);
    }

    private void render(WebView webView) {
        if (pageOk) {
            return;
        }
        String srv = "";
        try {
            if (getBridge() != null) {
                srv = " srv=" + getBridge().getServerUrl() + " host=" + getBridge().getHost();
            }
        } catch (Throwable t) {
            srv = " srv=err";
        }
        String text = "StepWhere 诊断 v" + appVersion()
                + " sdk=" + Build.VERSION.SDK_INT + srv
                + "\n" + describeWebViewPackage()
                + "\nurl=" + (webView == null ? "null" : webView.getUrl())
                + " p=" + (webView == null ? -1 : webView.getProgress())
                + " h=" + (webView == null ? -1 : webView.getContentHeight())
                + " js=" + (webView == null ? "?" : (webView.getSettings().getJavaScriptEnabled() ? "on" : "off"))
                + "\nev: " + evText()
                + "\n" + miniResult
                + "\n" + stateText;
        diag.setVisibility(View.VISIBLE);
        diag.setText(text);
    }

    private void runMiniTest() {
        try {
            final WebView mini = new WebView(this);
            mini.getSettings().setJavaScriptEnabled(true);
            mini.setWebViewClient(new WebViewClient() {
                @Override
                public void onPageFinished(WebView view, String url) {
                    view.evaluateJavascript(
                            "(function(){try{return document.getElementById('x').innerText+'/'+document.readyState;}catch(e){return 'JSERR '+e.message;}})()",
                            new ValueCallback<String>() {
                                @Override
                                public void onReceiveValue(String value) {
                                    miniResult.setLength(0);
                                    miniResult.append("mini=").append(value);
                                }
                            });
                }

                @Override
                public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                    miniResult.setLength(0);
                    miniResult.append("miniGONE crash=").append(detail != null && detail.didCrash());
                    return true;
                }
            });
            addContentView(mini, new ViewGroup.LayoutParams(1, 1));
            mini.loadDataWithBaseURL(
                    "https://mini.local/",
                    "<html><body><div id='x'>MINI_OK</div></body></html>",
                    "text/html",
                    "utf-8",
                    null);
        } catch (Throwable t) {
            miniResult.setLength(0);
            miniResult.append("miniERR ").append(t.getClass().getSimpleName());
        }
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

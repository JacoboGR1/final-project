(function () {
    const CONFIG = {
        orchestrationID: "a46e91b703ae469bbe90e70730dd9902_15bf7963-7a94-43d7-972f-8fec930f5875",
        hostURL: "https://au-syd.watson-orchestrate.cloud.ibm.com",
        rootElementID: "root",
        deploymentPlatform: "ibmcloud",
        crn: "crn:v1:bluemix:public:watsonx-orchestrate:au-syd:a/a46e91b703ae469bbe90e70730dd9902:15bf7963-7a94-43d7-972f-8fec930f5875::",
        chatOptions: {
            agentId: "0c9daeed-cf4a-4c68-8523-45f9877e06ac",
        },
    };

    let loadPromise = null;

    function ensureRoot() {
        let root = document.getElementById(CONFIG.rootElementID);
        if (!root) {
            root = document.createElement("div");
            root.id = CONFIG.rootElementID;
            document.body.appendChild(root);
        }
    }

    function loadWidget() {
        ensureRoot();
        window.wxOConfiguration = CONFIG;

        if (window.wxoLoader) {
            window.wxoLoader.init();
            return Promise.resolve();
        }

        if (loadPromise) return loadPromise;

        loadPromise = new Promise((resolve, reject) => {
            const script = document.createElement("script");
            script.src = `${CONFIG.hostURL}/wxochat/wxoLoader.js?embed=true`;
            script.async = true;
            script.addEventListener("load", () => {
                window.wxoLoader.init();
                resolve();
            });
            script.addEventListener("error", () => {
                loadPromise = null;
                reject(new Error("No se pudo cargar el chat de Watson Orchestrate."));
            });
            document.head.appendChild(script);
        });

        return loadPromise;
    }

    function clickLauncher() {
        const selectors = [
            "button[aria-label*='chat' i]",
            "button[title*='chat' i]",
            "[data-testid*='launcher' i]",
            "[class*='launcher' i] button",
        ];
        for (const selector of selectors) {
            const el = document.querySelector(selector);
            if (el instanceof HTMLElement) {
                el.click();
                return true;
            }
        }
        return false;
    }

    async function openChat(button) {
        const originalText = button.textContent;
        button.disabled = true;
        button.textContent = "Abriendo chat...";
        try {
            await loadWidget();
            setTimeout(clickLauncher, 350);
        } catch (err) {
            alert(err.message);
        } finally {
            button.disabled = false;
            button.textContent = originalText;
        }
    }

    document.addEventListener("click", event => {
        const button = event.target.closest("[data-watson-chat-open]");
        if (!button) return;
        event.preventDefault();
        openChat(button);
    });
})();

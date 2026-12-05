#include <windows.h>
#include <iostream>
#include <fstream>
#include <chrono>
#include <vector>

// 1. Struct updated to store exact hold duration
struct MacroAction {
    std::string action;
    long long delay_ms; 
    long long hold_duration_ms; // NEW: tracks how long S is held
};

std::vector<MacroAction> recordedActions;
auto lastTime = std::chrono::high_resolution_clock::now();

// Track key states
bool isWPressed = false;
bool isSPressed = false;

// Stopwatches for the slide
int lastSlideIndex = -1;
auto slideStartTime = std::chrono::high_resolution_clock::now();

LRESULT CALLBACK LowLevelKeyboardProc(int nCode, WPARAM wParam, LPARAM lParam) {
    auto now = std::chrono::high_resolution_clock::now();

    if (nCode == HC_ACTION) {
        KBDLLHOOKSTRUCT* pKeyBoard = (KBDLLHOOKSTRUCT*)lParam;
        
        if (wParam == WM_KEYDOWN && pKeyBoard->vkCode == VK_ESCAPE) {
            PostQuitMessage(0);
            return CallNextHookEx(NULL, nCode, wParam, lParam);
        }
        
        if (wParam == WM_KEYDOWN || wParam == WM_SYSKEYDOWN) {
            if (pKeyBoard->vkCode == 'W' && !isWPressed) {
                isWPressed = true;
                
                long long delay = std::chrono::duration_cast<std::chrono::milliseconds>(now - lastTime).count();
                recordedActions.push_back({"tap", delay, 0});
                lastTime = now;
                
                std::cout << "Jump (W) recorded. Delay: " << delay << "ms\n";
            }
            else if (pKeyBoard->vkCode == 'S' && !isSPressed) {
                isSPressed = true;
                
                long long delay = std::chrono::duration_cast<std::chrono::milliseconds>(now - lastTime).count();
                
                // Push the slide action, but leave hold_duration as 0 for now
                recordedActions.push_back({"hold", delay, 0});
                lastSlideIndex = recordedActions.size() - 1; // Remember which action this is
                slideStartTime = now; // Start the slide stopwatch
                
                lastTime = now;
                std::cout << "Slide (S) started. Delay: " << delay << "ms...\n";
            }
        }
        else if (wParam == WM_KEYUP || wParam == WM_SYSKEYUP) {
            if (pKeyBoard->vkCode == 'W') isWPressed = false;
            
            if (pKeyBoard->vkCode == 'S') {
                // When S is released, calculate exactly how long it was held
                if (isSPressed && lastSlideIndex != -1) {
                    long long hold_time = std::chrono::duration_cast<std::chrono::milliseconds>(now - slideStartTime).count();
                    
                    // Update the action in memory with the correct hold time
                    recordedActions[lastSlideIndex].hold_duration_ms = hold_time;
                    std::cout << " -> Slide (S) released! Held for " << hold_time << "ms\n";
                }
                isSPressed = false;
            }
        }
    }
    
    return CallNextHookEx(NULL, nCode, wParam, lParam);
}

int main(int argc, char* argv[]) {
    std::string filename = "gold.json";
    if (argc > 1) {
        filename = argv[1]; 
    }

    std::cout << "🚀 Macro Recorder Started.\n";
    std::cout << "Saving run data to: " << filename << "\n";
    std::cout << "Press 'W' to Jump, Hold 'S' to Slide.\n";
    std::cout << "Press 'ESC' to stop recording.\n\n";

    HHOOK keyboardHook = SetWindowsHookEx(WH_KEYBOARD_LL, LowLevelKeyboardProc, NULL, 0);
    if (keyboardHook == NULL) return 1;

    MSG msg;
    while (GetMessage(&msg, NULL, 0, 0) > 0) {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }

    UnhookWindowsHookEx(keyboardHook);

    std::cout << "\nRecording stopped. Saving to " << filename << "...\n";
    std::ofstream outFile(filename);
    
    outFile << "[\n";
    for (size_t i = 0; i < recordedActions.size(); ++i) {
        outFile << "  {\n";
        outFile << "    \"action\": \"" << recordedActions[i].action << "\",\n";
        
        double delaySeconds = recordedActions[i].delay_ms / 1000.0;
        outFile << "    \"delay\": " << delaySeconds << ",\n";
        
        if (recordedActions[i].action == "tap") {
            outFile << "    \"x\": 336, \"y\": 884\n";
        } else {
            // NEW: Write the actual, dynamic hold duration to the JSON!
            double holdSeconds = recordedActions[i].hold_duration_ms / 1000.0;
            outFile << "    \"x\": 1748, \"y\": 936,\n";
            outFile << "    \"hold_time\": " << holdSeconds << "\n"; 
        }
        
        outFile << "  }";
        if (i < recordedActions.size() - 1) outFile << ",";
        outFile << "\n";
    }
    outFile << "]\n";
    outFile.close();

    std::cout << "✅ Saved successfully!\n";
    return 0;
}
import subprocess

print("🛠️ Creating internal measurement script...")

# We use date +%s%3N to get the exact millisecond timestamp inside Android
sh_lines = [
    "#!/system/bin/sh",
    "start=$(date +%s%3N)",
    "input tap 200 500",
    "end=$(date +%s%3N)",
    "overhead=$((end - start))",
    "echo \"========================================\"",
    "echo \" ⏱️ EXACT TAP OVERHEAD: ${overhead} ms\"",
    "echo \"========================================\""
]

# Write to a local shell script (with utf-8 to prevent Windows errors)
with open("measure.sh", "w", newline='\n', encoding='utf-8') as f:
    f.write("\n".join(sh_lines) + "\n")

print("⏳ Pushing to emulator...")
subprocess.run(["adb", "-s", "127.0.0.1:16384", "push", "measure.sh", "/data/local/tmp/measure.sh"], capture_output=True)
subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "chmod", "777", "/data/local/tmp/measure.sh"], capture_output=True)

print("🚀 Running test natively inside Android OS...\n")
# Execute and let it print the result to your terminal
subprocess.run(["adb", "-s", "127.0.0.1:16384", "shell", "sh", "/data/local/tmp/measure.sh"])
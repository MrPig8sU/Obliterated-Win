// Obliterated.exe: starts the bundled Python (runtime\) on app\app.py, with no console window.
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

class Launcher {
    [STAThread]
    static void Main() {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string py = Path.Combine(root, "runtime", "pythonw.exe");             // bundled Python copy
        if (!File.Exists(py)) py = Path.Combine(root, "runtime", "Scripts", "pythonw.exe");  // venv made by setup.bat
        string app = Path.Combine(root, "app", "app.py");
        if (!File.Exists(py) || !File.Exists(app)) {
            MessageBox.Show("Obliterated is missing files. Run setup.bat first, and keep Obliterated.exe next to the app and runtime folders.", "Obliterated");
            return;
        }
        var psi = new ProcessStartInfo(py, "-s \"" + app + "\"");
        psi.WorkingDirectory = Path.Combine(root, "app");
        psi.UseShellExecute = false;
        string tmp = Path.Combine(root, "data", "tmp");
        Directory.CreateDirectory(tmp);
        psi.EnvironmentVariables["TEMP"] = tmp;
        psi.EnvironmentVariables["TMP"] = tmp;
        psi.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
        try { Process.Start(psi); }
        catch (Exception e) { MessageBox.Show("Couldn't start Obliterated:\n" + e.Message, "Obliterated"); }
    }
}

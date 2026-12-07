#!/usr/bin/env python3
"""Verify explicit terminal/SSH forwarding and independent shell selection."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

class TerminalExec(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="omztty terminal ")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.home = self.work / "home with spaces"
        self.home.mkdir()
        self.runtime = self.work / "suite runtime"
        (self.runtime / "bin").mkdir(parents=True)
        self.launcher = self.runtime / "bin/omztty"
        shutil.copy2(ROOT / "bin/omztty", self.launcher)
        (self.runtime / "VERSION").write_text("test-version\n")
        self.ztty = self.work / "selected ztty"
        self.ztty.write_text(
            "#!/usr/bin/env python3\nimport json,os,sys\n"
            "keys=('ZTTY_SOCKET','ZDOTDIR','SHELL','PATH','TERM_PROGRAM')\n"
            "print(json.dumps({'exe':sys.argv[0],'args':sys.argv[1:],"
            "'env':{k:os.getenv(k) for k in keys}}))\n")
        self.ztty.chmod(0o755)
        self.env = {k:v for k,v in os.environ.items()
                    if not k.startswith(("XDG_","ZSHARD_","OMZTTY_","ZTTY_","ZDOTDIR"))}
        self.env.update(HOME=str(self.home),OMZTTY_ZTTY=str(self.ztty),
                        XDG_CONFIG_HOME=str(self.home / ".config"))
        self.marker = self.work / "MUST_NOT_EXECUTE"

    def invoke(self, command, *args, code=0):
        result = subprocess.run([str(self.launcher),command,*args],env=self.env,
                                cwd=self.work,text=True,capture_output=True,timeout=5)
        self.assertEqual(result.returncode,code,(result.stdout,result.stderr))
        return result

    def forwarded(self, command, *args):
        return json.loads(self.invoke(command,*args).stdout)

    def test_terminal_commands_preserve_every_argument(self):
        cases = [[],["--version"],["--config","custom appearance","--geometry","80x24"],
                 ["--name","-e","--font","--","--","program","-e",""],
                 ["--unknown","value"],["-e"],["--execute"],["--"]]
        for command in ("terminal","ztty"):
            for args in cases:
                with self.subTest(command=command,args=args):
                    self.assertEqual(self.forwarded(command,*args)["args"],args)

    def test_commands_never_evaluate_shell_syntax(self):
        args = ["--title","two words","-e","program","","line one\nline two",
                "'quotes'; echo nope",f"$(touch '{self.marker}')",chr(96)+"false"+chr(96)]
        self.assertEqual(self.forwarded("terminal",*args)["args"],args)
        self.assertFalse(self.marker.exists())

    def test_remote_arguments_use_the_same_terminal(self):
        args = ["--terminal","-i","key with spaces","server","work","--",
                "/bin/printf","a'b","",f"$(touch '{self.marker}')"]
        result = self.forwarded("ssh",*args)
        self.assertEqual(result["exe"],str(self.ztty))
        self.assertEqual(result["args"],["ssh",*args])
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.forwarded("ssh","--help")["args"],["ssh","--help"])

    def test_terminal_preserves_environment_without_hidden_configuration(self):
        original = dict(ZTTY_SOCKET="@explicit-broker",ZDOTDIR="/original setting",
                        SHELL="/bin/sh",TERM_PROGRAM="parent-terminal")
        self.env.update(original,OMZTTY_SOCKET="@obsolete-suite-setting",OMZTTY_ZRUN="/missing")
        for command in ("terminal","ztty","ssh"):
            result = self.forwarded(command)
            self.assertEqual(result["env"],dict(original,PATH=self.env["PATH"]))
        self.assertFalse((self.home / ".config").exists())
        self.assertFalse((self.home / ".local").exists())

    def test_unset_broker_remains_unset(self):
        self.env["OMZTTY_SOCKET"] = "@obsolete-suite-setting"
        self.assertIsNone(self.forwarded("terminal")["env"]["ZTTY_SOCKET"])

    def test_path_order_is_respected(self):
        first = self.work / "first tools";second = self.work / "second tools"
        first.mkdir();second.mkdir()
        shutil.copy2(self.ztty,first / "ztty")
        (second / "ztty").write_text("#!/bin/sh\nexit 99\n")
        (second / "ztty").chmod(0o755)
        self.env.pop("OMZTTY_ZTTY")
        self.env["PATH"] = os.pathsep.join([str(first),str(second),self.env["PATH"]])
        self.assertEqual(self.forwarded("terminal")["exe"],str(first / "ztty"))

    def test_relative_path_is_resolved_before_execution(self):
        tools = self.work / "relative tools";tools.mkdir()
        shutil.copy2(self.ztty,tools / "ztty")
        self.env.pop("OMZTTY_ZTTY")
        self.env["PATH"] = "relative tools" + os.pathsep + self.env["PATH"]
        self.assertEqual(self.forwarded("ssh","host")["exe"],str(tools / "ztty"))

    def test_invalid_explicit_terminal_is_not_silently_replaced(self):
        for path in ("relative/ztty",str(self.work / "missing"),str(self.work)):
            self.env["OMZTTY_ZTTY"] = path
            self.assertIn("absolute executable path",self.invoke("terminal",code=126).stderr)

    def test_missing_terminal_has_an_actionable_error(self):
        tools = self.work / "minimal path";tools.mkdir()
        (tools / "readlink").symlink_to(shutil.which("readlink"))
        self.env.pop("OMZTTY_ZTTY")
        self.env["PATH"] = str(tools)
        self.assertIn("available on PATH",self.invoke("ssh","host",code=127).stderr)

    def test_stdout_stderr_and_exit_status_survive_exec(self):
        self.ztty.write_text("#!/bin/sh\nprintf 'out\\n'\nprintf 'err\\n' >&2\nexit 23\n")
        for command in ("terminal","ssh"):
            result=self.invoke(command,code=23)
            self.assertEqual((result.stdout,result.stderr),("out\n","err\n"))

    def test_native_shell_is_explicit_and_preserves_environment(self):
        native=self.work / "native shell"
        native.write_text("#!/usr/bin/env python3\nimport json,os,sys\n"
                          "if sys.argv[1:]==['--native-shell-version']:print('1')\n"
                          "else:print(json.dumps([sys.argv[1:],os.getenv('ZDOTDIR'),os.getenv('PATH')]))\n")
        native.chmod(0o755)
        self.env.update(OMZTTY_ZRUN=str(native),ZDOTDIR="/original shell setting")
        args=["-c","literal; input","two words",""]
        result=json.loads(self.invoke("shell",*args).stdout)
        self.assertEqual(result,[args,self.env["ZDOTDIR"],self.env["PATH"]])
        self.assertFalse((self.home / ".local").exists())

    def test_shell_override_does_not_affect_terminal_launches(self):
        self.env["OMZTTY_ZRUN"]="relative native shell"
        self.assertIn("OMZTTY_ZRUN",self.invoke("shell",code=126).stderr)
        self.assertEqual(self.forwarded("terminal")["args"],[])

if __name__=="__main__":
    unittest.main(verbosity=2)

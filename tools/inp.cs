// probe input helper: inp.exe click X Y | move X Y | key VK | down VK | up VK | drag X Y X2 Y2 | text STRING | wait MS  (client coordinates), chained
using System; using System.Runtime.InteropServices; using System.Threading;
class P {
 [StructLayout(LayoutKind.Sequential)] struct MI { public int dx, dy, data, flags, time; public IntPtr extra; }
 [StructLayout(LayoutKind.Sequential)] struct KI { public short vk, scan; public int flags, time; public IntPtr extra; }
 [StructLayout(LayoutKind.Explicit)] struct U { [FieldOffset(0)] public MI m; [FieldOffset(0)] public KI k; }
 [StructLayout(LayoutKind.Sequential)] struct IN { public int type; public U u; }
 [StructLayout(LayoutKind.Sequential)] struct PT { public int x, y; }
 [DllImport("user32")] static extern int SendInput(int n, IN[] i, int cb);
 [DllImport("user32", CharSet=CharSet.Ansi)] static extern IntPtr FindWindowA(string c, string t);
 [DllImport("user32")] static extern bool ClientToScreen(IntPtr h, ref PT p);
 [DllImport("user32")] static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32")] static extern IntPtr GetForegroundWindow();
 [DllImport("user32")] static extern bool GetCursorPos(out PT p);
 [DllImport("user32")] static extern int GetSystemMetrics(int i);
 [DllImport("user32")] static extern short MapVirtualKeyA(int c, int t);
 [DllImport("user32")] static extern short VkKeyScanA(byte c);
 [DllImport("user32", CharSet=CharSet.Ansi)] static extern IntPtr OpenDesktopA(string n, int f, bool inherit, int access);
 [DllImport("user32")] static extern bool SetThreadDesktop(IntPtr d);
 [DllImport("user32")] static extern bool SwitchDesktop(IntPtr d);
 // Two clients in one Wine session have a desktop each (COOP_DESKTOP); Wine takes input only for the desktop switched to.
 static void Desk(string name) { if (string.IsNullOrEmpty(name)) return; IntPtr d=OpenDesktopA(name,0,false,0x1FF);
  if (d==IntPtr.Zero || !SetThreadDesktop(d) || !SwitchDesktop(d)) { Console.WriteLine("no desktop "+name); Environment.Exit(3); } }
 static void Send(IN i) { SendInput(1, new[]{i}, Marshal.SizeOf(typeof(IN))); Thread.Sleep(60); }
 static void M(int f, int x, int y) { var i = new IN(); i.type=0; i.u.m.dx=x; i.u.m.dy=y; i.u.m.flags=f; Send(i); }
 static void K(int vk, bool up) { var i = new IN(); i.type=1; i.u.k.vk=(short)vk; i.u.k.scan=MapVirtualKeyA(vk,0); i.u.k.flags=up?2:0; Send(i); }
 static void Main(string[] a) {
  Desk(Environment.GetEnvironmentVariable("COOP_DESKTOP"));
  IntPtr h = FindWindowA(null, a[0]); Console.WriteLine("win "+h+" fg "+GetForegroundWindow()); SetForegroundWindow(h);
  for (int n=1; n<a.Length;) { string c=a[n++];
   if (c=="wait") Thread.Sleep(int.Parse(a[n++]));
   else if (c=="key") { int v=Convert.ToInt32(a[n++],16); K(v,false); K(v,true); }
   else if (c=="down" || c=="up") { K(Convert.ToInt32(a[n++],16), c=="up"); Thread.Sleep(100); }
   else if (c=="text") foreach (char ch in a[n++]) { int v=VkKeyScanA((byte)ch); if((v&256)!=0)K(16,false); K(v&255,false); K(v&255,true); if((v&256)!=0)K(16,true); }
   else { var p=new PT{x=int.Parse(a[n++]),y=int.Parse(a[n++])}; ClientToScreen(h, ref p);
    int w=GetSystemMetrics(0), t=GetSystemMetrics(1);
    M(0x8001,(p.x-3)*65536/w+1,p.y*65536/t+1); M(0x8001,p.x*65536/w+1,p.y*65536/t+1); PT q; GetCursorPos(out q); Console.WriteLine("want "+p.x+","+p.y+" got "+q.x+","+q.y+" scr "+w+"x"+t);
    if (c=="click") { Thread.Sleep(150); M(2,0,0); Thread.Sleep(80); M(4,0,0); }
    if (c=="drag") { var e=new PT{x=int.Parse(a[n++]),y=int.Parse(a[n++])}; ClientToScreen(h, ref e); Thread.Sleep(150); M(2,0,0); Thread.Sleep(150);
     for (int i=1; i<=10; i++) M(0x8001,(p.x+(e.x-p.x)*i/10)*65536/w+1,(p.y+(e.y-p.y)*i/10)*65536/t+1); Thread.Sleep(150); M(4,0,0); } } } } }

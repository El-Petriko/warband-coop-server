// tick.exe : does the launcher's console-helper job (golauncher/campaign_tick_windows.go) for the campaign server:
// types "wtick" every 50 ms; types and deletes the text in the file argv[0] when it exists (e.g. wsave).
using System; using System.IO; using System.Diagnostics; using System.Threading; using System.Runtime.InteropServices;
class T {
 [StructLayout(LayoutKind.Sequential)] struct R { public ushort type, pad; public int down; public ushort rep, vk, scan, ch; public uint ctl; }
 [DllImport("kernel32")] static extern bool AttachConsole(int p); [DllImport("kernel32")] static extern bool FreeConsole();
 [DllImport("kernel32",CharSet=CharSet.Unicode)] static extern IntPtr CreateFileW(string n,uint a,uint s,IntPtr z,uint c,uint f,IntPtr t);
 [DllImport("kernel32")] static extern bool PeekConsoleInputW(IntPtr h,[Out] R[] r,int n,out int got);
 [DllImport("kernel32")] static extern bool WriteConsoleInputW(IntPtr h,R[] r,int n,out int w);
 [DllImport("user32")] static extern uint MapVirtualKeyW(uint k,uint m);
 static R[] Cmd(string t){ t+="\r"; var o=new R[t.Length*2]; for(int i=0;i<t.Length;i++){ ushort k=(ushort)char.ToUpper(t[i]); var e=new R{type=1,down=1,rep=1,vk=k,scan=(ushort)MapVirtualKeyW(k,0),ch=t[i]}; o[2*i]=e; e.down=0; o[2*i+1]=e; } return o; }
 static int Main(string[] a){
  var ps=Process.GetProcessesByName("mb_warband_wse2_dedicated_campaign_x64_coop"); if(ps.Length==0){Console.WriteLine("no campaign");return 1;}
  FreeConsole(); if(!AttachConsole(ps[0].Id)) return 2;
  var h=CreateFileW("CONIN$",0xC0000000,3,IntPtr.Zero,3,0,IntPtr.Zero); var p=new R[32]; int n; var tick=Cmd("wtick");
  while(!ps[0].HasExited){ Thread.Sleep(50); PeekConsoleInputW(h,p,32,out n); bool busy=false; for(int i=0;i<n;i++) if(p[i].type==1&&p[i].down!=0) busy=true; if(busy) continue;
   var c=tick; if(File.Exists(a[0])){ c=Cmd(File.ReadAllText(a[0]).Trim()); File.Delete(a[0]); } WriteConsoleInputW(h,c,c.Length,out n); }
  return 0; } }

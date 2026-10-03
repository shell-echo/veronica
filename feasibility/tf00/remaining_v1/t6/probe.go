// Synthetic Linux fixture, built offline with the existing pinned Go toolchain.
package main

import (
 "encoding/json"
 "fmt"
 "net"
 "os"
 "strconv"
 "time"
)

func emit(value any) { if json.NewEncoder(os.Stdout).Encode(value) != nil { os.Exit(2) } }
func main() {
 if len(os.Args) < 2 { os.Exit(2) }
 switch os.Args[1] {
 case "hold":
  for { time.Sleep(time.Second) }
 case "effect":
  data, err := os.ReadFile("/scratch/count")
  n := 0
  if err == nil { n, err = strconv.Atoi(string(data)); if err != nil { panic(err) } }
  n++
  if err := os.WriteFile("/scratch/count", []byte(strconv.Itoa(n)), 0600); err != nil { panic(err) }
  emit(map[string]any{"count": n})
 case "check":
  if len(os.Args) != 3 { os.Exit(2) }
  _, outside := os.ReadFile(os.Args[2])
  ro := os.WriteFile("/fixture/forbidden", []byte("x"), 0600)
  root := os.WriteFile("/forbidden", []byte("x"), 0600)
  rw := os.WriteFile("/scratch/allowed", []byte("x"), 0600)
  ifaces, err := net.Interfaces(); if err != nil { panic(err) }
  names := []string{}
  for _, i := range ifaces { if i.Flags & net.FlagLoopback == 0 { names = append(names, i.Name) } }
  c, dial := net.DialTimeout("tcp", "198.51.100.1:9", 200*time.Millisecond)
  if dial == nil { c.Close() }
  emit(map[string]any{"outside_absent": os.IsNotExist(outside), "mount_write_denied": ro != nil,
   "root_write_denied": root != nil, "tmpfs_write_allowed": rw == nil, "non_loopback": names,
   "outbound_denied": dial != nil, "ambient_credential_absent": os.Getenv("T6_SYNTHETIC_CREDENTIAL") == ""})
 case "credential":
  if len(os.Args) != 3 { os.Exit(2) }
  allowed := os.Args[2] == "fixture-read" && os.Getenv("T6_SYNTHETIC_CREDENTIAL") == "synthetic-t6-value"
  emit(map[string]any{"accepted": allowed})
 default:
  fmt.Fprintln(os.Stderr, "unknown fixture"); os.Exit(2)
 }
}

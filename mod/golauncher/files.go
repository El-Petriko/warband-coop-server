package main

// Dosya islemleri: Warband klasorunu bulma, Workshop'tan gelen modulu Modules'e kurma,
// Native kaynaklarini kopyalama, istemci yamasi, ayarlar/dunyalar ve kayit dosyalari.

import (
	"bytes"
	"crypto/rand"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

const modName = "CoopCampaign"
const campaignSaveVersion = 1601

// Compiled data and scripts used by the campaign save layout and checkpoint logic.
// Common compiled gameplay data and server IPC. Local language and user config are excluded.
var campaignModuleFiles = []string{
	"actions.txt", "conversation.txt", "dialog_states.txt", "factions.txt", "game_variables.txt",
	"info_pages.txt", "item_kinds1.txt", "map_icons.txt", "map.txt", "menus.txt", "meshes.txt",
	"mission_templates.txt", "music.txt", "particle_systems.txt", "parties.txt", "party_templates.txt",
	"postfx.txt", "presentations.txt", "quests.txt", "quick_strings.txt", "scene_props.txt", "scenes.txt",
	"scripts.txt", "simple_triggers.txt", "skills.txt", "skins.txt", "sounds.txt", "strings.txt",
	"tableau_materials.txt", "triggers.txt", "troops.txt", "variables.txt", "module.ini", "module_config.ini",
	"lua/main.lua", "lua/coop/battle_ipc.lua", "lua/coop/text.lua",
}

func requireRegularFile(path string) error {
	info, err := os.Stat(path)
	if err != nil {
		return err
	}
	if !info.Mode().IsRegular() {
		return fmt.Errorf("not a regular file")
	}
	return nil
}

func clientDependency(root string) (filename, failure string) {
	for _, name := range []string{origExe, "steam_api64.dll"} {
		if err := requireRegularFile(filepath.Join(root, name)); err != nil {
			if os.IsNotExist(err) {
				return name, "err_wse2_missing"
			}
			return name, "err_wse2_unreadable"
		}
	}
	return "", ""
}

func prepareLocalNativeMap(root string) error {
	target := filepath.Join(root, "Modules", modName, "map.txt")
	if _, err := os.Stat(target); err == nil {
		return nil // Existing installations keep their map. The manifest verifies it before launch.
	} else if !os.IsNotExist(err) {
		return err
	}
	data, err := os.ReadFile(filepath.Join(filepath.Dir(target), "build-manifest.json"))
	if err != nil {
		return err
	}
	var manifest struct {
		Files map[string]string `json:"files"`
	}
	if err := json.Unmarshal(data, &manifest); err != nil {
		return err
	}
	source := filepath.Join(root, "Modules", "Native", "map.txt")
	if expected := manifest.Files["map.txt"]; expected == "" || fileSHA256(source) != expected {
		return fmt.Errorf("unexpected Native map digest")
	}
	return copyFile(source, target)
}

func checkModuleDestination(path, boundary string) error {
	for path != boundary {
		if entry, err := os.Lstat(path); err == nil && entry.Mode()&os.ModeSymlink != 0 {
			return fmt.Errorf("linked module destination is unsupported")
		}
		parent := filepath.Dir(path)
		if parent == path {
			return fmt.Errorf("module destination escaped its boundary")
		}
		path = parent
	}
	return nil
}

// ---------------------------------------------------------------- Warband klasoru

// isWarbandRoot: Warband klasoru (WSE2 kurulu olmasa da tanınır)
func isWarbandRoot(p string) bool {
	if st, err := os.Stat(filepath.Join(p, "Modules")); err != nil || !st.IsDir() {
		return false
	}
	native, err := os.Stat(filepath.Join(p, "Modules", "Native"))
	return err == nil && native.IsDir() && requireRegularFile(filepath.Join(p, "mb_warband.exe")) == nil
}

// findWarbandRoot: once programin kendi konumundan yukari (Modules\CoopCampaign\...), sonra
// Steam kutuphaneleri (Workshop klasorunden calisiyorsa).
func findWarbandRoot(exeDir string) string {
	p := exeDir
	for i := 0; i < 5; i++ {
		if isWarbandRoot(p) {
			return p
		}
		np := filepath.Dir(p)
		if np == p {
			break
		}
		p = np
	}
	libs := []string{}
	for _, sr := range steamRoots() {
		libs = append(libs, sr)
		vdf, err := os.ReadFile(filepath.Join(sr, "steamapps", "libraryfolders.vdf"))
		if err == nil {
			re := regexp.MustCompile(`"path"\s+"([^"]+)"`)
			for _, m := range re.FindAllStringSubmatch(string(vdf), -1) {
				libs = append(libs, strings.ReplaceAll(m[1], `\\`, `\`))
			}
		}
	}
	// Workshop klasoru: <kutuphane>\steamapps\workshop\content\48700\<id> -> <kutuphane>
	if i := strings.Index(strings.ToLower(exeDir), `\steamapps\workshop\`); i > 0 {
		libs = append([]string{exeDir[:i]}, libs...)
	}
	libs = append(libs, `C:\Program Files (x86)\Steam`, `C:\Program Files\Steam`)
	return findWarbandInLibraries(libs)
}

func findWarbandInLibraries(libs []string) string {
	manifestDir := regexp.MustCompile(`(?i)"installdir"\s+"([^"]+)"`)
	fallback := ""
	for _, l := range libs {
		dir := "MountBlade Warband"
		if data, err := os.ReadFile(filepath.Join(l, "steamapps", "appmanifest_48700.acf")); err == nil {
			if m := manifestDir.FindSubmatch(data); len(m) == 2 && !strings.ContainsAny(string(m[1]), `\/:`) && m[1][0] != '.' {
				dir = string(m[1])
			}
		}
		c := filepath.Join(l, "steamapps", "common", dir)
		if isWarbandRoot(c) {
			if _, failure := clientDependency(c); failure == "" {
				return c
			}
			if fallback == "" {
				fallback = c
			}
		}
	}
	return fallback
}

// ---------------------------------------------------------------- modul kurulumu

var installSkip = map[string]bool{"launcher_settings.json": true}

var serverTemplateFiles = map[string]bool{
	"server_config.ini": true, "campaign.txt": true,
	"battle_config_0.ini": true, "battle_0.txt": true,
}

func fileSHA256(path string) string {
	b, err := os.ReadFile(path)
	if err != nil {
		return ""
	}
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:])
}

// syncModule: program Modules\CoopCampaign disinda (Workshop klasorunde) calisiyorsa
// modulu oraya kopyalar. SHA-256 ile icerik degisikligini yakalar (Workshop eski timestamp biraksa da gunceller).
func syncModule(srcDir, dstDir string, log func(string)) (int, error) {
	return syncModuleFiles(srcDir, dstDir, nil, log)
}

func syncWorkshopModule(srcDir, dstDir string, log func(string)) (int, error) {
	raw, err := os.ReadFile(filepath.Join(srcDir, "build-manifest.json"))
	if err != nil {
		return 0, err
	}
	var manifest struct {
		Protocol int               `json:"protocol"`
		Files    map[string]string `json:"files"`
	}
	if err := json.Unmarshal(raw, &manifest); err != nil {
		return 0, err
	}
	if fmt.Sprintf("v%d", manifest.Protocol) != versionTag || len(manifest.Files) > 96 {
		return 0, fmt.Errorf("unexpected Workshop manifest")
	}
	for _, name := range campaignModuleFiles {
		if manifest.Files[name] == "" {
			return 0, fmt.Errorf("missing required module file")
		}
	}
	allowed := map[string]bool{"build-manifest.json": true}
	for name, hash := range manifest.Files {
		if !validWorkshopPath(name) || len(hash) != 64 {
			return 0, fmt.Errorf("unexpected Workshop file entry")
		}
		if name == "map.txt" {
			continue // Restored from the player's Native installation.
		}
		path := filepath.Join(srcDir, filepath.FromSlash(name))
		info, err := os.Lstat(path)
		if err != nil || !info.Mode().IsRegular() || fileSHA256(path) != hash {
			return 0, fmt.Errorf("Workshop file failed integrity check")
		}
		allowed[name] = true
	}
	return syncModuleFiles(srcDir, dstDir, allowed, log)
}

// gameLanguages: what the game itself can speak. Codes are the folder names of Native; Russian comes from WSE2 and from us.
var gameLanguages = []string{"tr", "en", "cns", "pl", "de", "fr", "es", "ru"}

// ownTexts is read after the files of Native: one file for each language but Turkish, which has three of its own.
const ownTexts = "z_coop.csv"

// setGameLanguage writes the file from which WSE2 (game and servers) takes the language at its start.
// Called when the player picks a language here and before the servers or the game start. False: nothing to change.
func setGameLanguage(lang string) (bool, error) {
	if !slices.Contains(gameLanguages, lang) {
		lang = "en" // the launcher speaks it, the game does not (Portuguese): never in whatever it spoke before
	}
	dir := filepath.Join(filepath.Dir(settingsDir()), "Mount&Blade Warband WSE2")
	path := filepath.Join(dir, "language.txt")
	if old, err := os.ReadFile(path); err == nil && strings.TrimSpace(string(old)) == lang {
		return false, nil
	}
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return false, err
	}
	return true, writeFileAtomic(path, []byte(lang))
}

func validWorkshopPath(name string) bool {
	if lang, ok := strings.CutSuffix(strings.TrimPrefix(name, "languages/"), "/"+ownTexts); ok && strings.HasPrefix(name, "languages/") {
		return slices.Contains(gameLanguages, lang)
	}
	switch name {
	case "module.ini", "module_config.ini", "CoopCampaignLauncher.exe",
		"client/rgl_config.ini", "languages/tr/game_menus.csv", "languages/tr/quick_strings.csv", "languages/tr/strings.csv",
		"lua/main.lua", "lua/coop/battle_ipc.lua", "lua/coop/text.lua", "server/campaign.txt", "server/server_config.ini",
		"server/battle_0.txt", "server/battle_1.txt", "server/battle_config_0.ini", "server/battle_config_1.ini",
		"server/migrations/001_v17_fsm_txlog.sql",
		"Resource/coop_social.brf", // v44: sitting, eating, dancing
		"Sounds/coop_clap.ogg",     // v46
		"actions.txt", "conversation.txt", "dialog_states.txt", "factions.txt", "game_variables.txt",
		"info_pages.txt", "item_kinds1.txt", "map_icons.txt", "map.txt", "menus.txt", "meshes.txt",
		"mission_templates.txt", "music.txt", "particle_systems.txt", "parties.txt", "party_templates.txt",
		"postfx.txt", "presentations.txt", "quests.txt", "quick_strings.txt", "scene_props.txt", "scenes.txt",
		"scripts.txt", "simple_triggers.txt", "skills.txt", "skins.txt", "sounds.txt", "strings.txt",
		"tableau_materials.txt", "triggers.txt", "troops.txt", "variables.txt":
		return true
	}
	return false
}

func syncModuleFiles(srcDir, dstDir string, allowed map[string]bool, log func(string)) (int, error) {
	if sameDir(srcDir, dstDir) {
		return 0, nil
	}
	n := 0
	err := filepath.Walk(srcDir, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}
		rel, _ := filepath.Rel(srcDir, path)
		if rel == "." {
			return nil
		}
		if info.Mode()&os.ModeSymlink != 0 {
			return fmt.Errorf("linked module input is unsupported")
		}
		if info.IsDir() {
			return nil // Checked destinations are created only for files being copied.
		}
		if allowed != nil && !allowed[filepath.ToSlash(rel)] {
			return nil
		}
		low := strings.ToLower(info.Name())
		if installSkip[low] || strings.HasSuffix(low, ".exe") || strings.HasSuffix(low, ".log") {
			return nil
		}
		dst := filepath.Join(dstDir, rel)
		if err := checkModuleDestination(dst, filepath.Dir(dstDir)); err != nil {
			return err
		}
		if strings.HasPrefix(strings.ToLower(rel), "server"+string(filepath.Separator)) && !serverTemplateFiles[low] {
			if _, e := os.Stat(dst); e == nil {
				return nil // kullanicinin ozel sunucu dosyalarini ezme; 4 temel sablonu guncelle
			}
		}
		if filepath.ToSlash(strings.ToLower(rel)) == "server/server_config.ini" {
			fresh, e := os.ReadFile(path)
			if e != nil {
				return e
			}
			if old, e := os.ReadFile(dst); e == nil {
				kept := keepCoopSettings(string(fresh), string(old))
				if kept == string(old) {
					return nil
				}
				if kept != string(fresh) {
					if e := os.WriteFile(dst, []byte(kept), 0o644); e != nil {
						return e
					}
					n++
					return nil
				}
			}
		}
		if di, e := os.Stat(dst); e == nil && di.Size() == info.Size() && fileSHA256(path) == fileSHA256(dst) {
			return nil
		}
		if e := copyFile(path, dst); e != nil {
			return e
		}
		n++
		return nil
	})
	if n > 0 {
		log(fmt.Sprintf("[KURULUM] %d dosya Modules\\%s klasorune guncellendi.", n, modName))
	}
	return n, err
}

var coopSetting = regexp.MustCompile(`(?m)^[ \t]*([A-Za-z_]+)[ \t]*=[ \t]*(-?\d+)[ \t]*\r?$`)

// keepCoopSettings returns the new server_config.ini with the numbers the player wrote under [Coop].
func keepCoopSettings(fresh, old string) string {
	i, j := strings.Index(fresh, "[Coop]"), strings.Index(old, "[Coop]")
	if i < 0 || j < 0 {
		return fresh
	}
	own := map[string]string{}
	for _, m := range coopSetting.FindAllStringSubmatch(old[j:], -1) {
		own[m[1]] = m[2]
	}
	// The default was 150 before v34. Nobody chose that number, so the new default replaces it.
	if own["battle_size"] == "150" && !strings.Contains(old, "varsayilan 200") {
		delete(own, "battle_size")
	}
	return fresh[:i] + coopSetting.ReplaceAllStringFunc(fresh[i:], func(line string) string {
		m := coopSetting.FindStringSubmatch(line)
		if v, ok := own[m[1]]; ok && v != m[2] {
			end := ""
			if strings.HasSuffix(line, "\r") {
				end = "\r"
			}
			return m[1] + "=" + v + end
		}
		return line
	})
}

// Turkish suffixes such as {.e} or {'nin}. Some game builds print them as UNRECOGNIZED TOKEN.
var suffixToken = regexp.MustCompile(`['’]?\{[.'’]([^\s{}/?:]*)\}`)

func cleanSuffixTokens(s string) string {
	return suffixToken.ReplaceAllStringFunc(s, func(m string) string {
		if word := suffixToken.FindStringSubmatch(m)[1]; word != "" {
			return "'" + word
		}
		return ""
	})
}

// cleanTurkishTexts writes clean copies of such lines into the module's own Turkish files, which the game
// reads last. The files of the game and of Native are only read.
func cleanTurkishTexts(root string, log func(string)) {
	own := filepath.Join(root, "Modules", modName, "languages", "tr")
	lines, files := 0, map[string]bool{}
	sources := []string{filepath.Join(root, "Modules", "Native", "languages", "tr"), filepath.Join(root, "languages", "tr")}
	for _, dir := range append([]string{own}, sources...) {
		found, _ := filepath.Glob(filepath.Join(dir, "*.csv"))
		for _, path := range found {
			files[strings.ToLower(filepath.Base(path))] = true
		}
	}
	for name := range files {
		target := filepath.Join(own, name)
		raw, err := os.ReadFile(target)
		if err != nil && !os.IsNotExist(err) {
			continue
		}
		text := strings.TrimPrefix(string(raw), "\ufeff")
		if !utf8.ValidString(text) {
			continue
		}
		clean := cleanSuffixTokens(text)
		have := map[string]bool{}
		for _, line := range strings.Split(clean, "\n") {
			if key, _, ok := strings.Cut(line, "|"); ok {
				have[key] = true
			}
		}
		for _, dir := range sources {
			data, err := os.ReadFile(filepath.Join(dir, name))
			if err != nil || !utf8.Valid(data) {
				continue
			}
			for _, line := range strings.Split(strings.TrimPrefix(string(data), "\ufeff"), "\n") {
				line = strings.TrimRight(line, "\r")
				key, _, ok := strings.Cut(line, "|")
				if !ok || have[key] {
					continue
				}
				fixed := cleanSuffixTokens(line)
				if fixed == line {
					continue
				}
				have[key] = true
				if clean != "" && !strings.HasSuffix(clean, "\n") {
					clean += "\r\n"
				}
				clean += fixed + "\r\n"
				lines++
			}
		}
		if clean == text {
			continue
		}
		if err := os.MkdirAll(own, 0o755); err != nil {
			return
		}
		if err := writeFileAtomic(target, []byte(clean)); err != nil {
			log(fmt.Sprintf("[KURULUM] %s temizlenemedi: %v", name, err))
		}
	}
	if lines > 0 {
		log(fmt.Sprintf("[KURULUM] Turkce metinlerde %d satirin ekleri duzeltildi.", lines))
	}
}

func writeFileAtomic(path string, data []byte) error {
	tmp := path + ".tmp"
	if err := os.WriteFile(tmp, data, 0o644); err != nil {
		return err
	}
	if err := os.Rename(tmp, path); err != nil {
		os.Remove(tmp)
		return err
	}
	return nil
}

// copyNativeResources: Data, languages, Textures... altindaki eksik dosyalari dosya bazli Native'den tamamlar
func copyNativeResources(root string, log func(string)) {
	modDir := filepath.Join(root, "Modules", modName)
	for _, d := range []string{"Data", "languages", "Music", "Resource", "SceneObj", "Sounds", "Textures"} {
		dst := filepath.Join(modDir, d)
		src := filepath.Join(root, "Modules", "Native", d)
		if _, e := os.Stat(src); e != nil {
			continue
		}
		added := copyMissingTree(src, dst)
		if added > 0 {
			log(fmt.Sprintf("[KURULUM] Native %s icinden %d eksik dosya tamamlandi.", d, added))
		}
	}
}

func copyMissingTree(src, dst string) int {
	added := 0
	filepath.Walk(src, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil
		}
		rel, _ := filepath.Rel(src, path)
		target := filepath.Join(dst, rel)
		if info.IsDir() {
			return os.MkdirAll(target, 0o755)
		}
		if _, e := os.Stat(target); e == nil {
			return nil // mevcut CoopCampaign dosyasini ezme
		}
		if copyFile(path, target) == nil {
			added++
		}
		return nil
	})
	return added
}

// ensureClientConfig: client/rgl_config.ini yoksa olusturur; varsa grafik ayarlarini bozmadan [Network] satirlarini garantiler
func ensureClientConfig(root string, log func(string)) {
	cfgPath := filepath.Join(root, "Modules", modName, "client", "rgl_config.ini")
	os.MkdirAll(filepath.Dir(cfgPath), 0o755)
	required := [][2]string{
		{"bBreakWarbandCompatibility", "true"},
		{"bHasMultiplayerCampaign", "true"},
		{"iNumPlayersLimit", "250"},
	}
	b, err := os.ReadFile(cfgPath)
	if err != nil {
		var sb strings.Builder
		sb.WriteString("[Network]\r\n")
		for _, kv := range required {
			sb.WriteString(kv[0] + "=" + kv[1] + "\r\n")
		}
		if os.WriteFile(cfgPath, []byte(sb.String()), 0o644) == nil {
			log("[KURULUM] client\\rgl_config.ini varsayilan ag ayarlariyla olusturuldu.")
		}
		return
	}
	t := string(b)
	orig := t
	for _, kv := range required {
		re := regexp.MustCompile(`(?m)^` + regexp.QuoteMeta(kv[0]) + `=.*$`)
		if re.MatchString(t) {
			t = re.ReplaceAllString(t, kv[0]+"="+kv[1])
		} else if idx := strings.Index(t, "[Network]"); idx >= 0 {
			eol := strings.Index(t[idx:], "\n")
			if eol < 0 {
				t += "\r\n" + kv[0] + "=" + kv[1] + "\r\n"
			} else {
				pos := idx + eol + 1
				t = t[:pos] + kv[0] + "=" + kv[1] + "\r\n" + t[pos:]
			}
		} else {
			t = strings.TrimRight(t, "\r\n") + "\r\n[Network]\r\n" + kv[0] + "=" + kv[1] + "\r\n"
		}
	}
	if t != orig {
		_ = os.WriteFile(cfgPath, []byte(t), 0o644)
		log("[KURULUM] client\\rgl_config.ini zorunlu [Network] satirlari dogrulandi.")
	}
}

func sameDir(a, b string) bool {
	aa, _ := filepath.Abs(a)
	bb, _ := filepath.Abs(b)
	return strings.EqualFold(filepath.Clean(aa), filepath.Clean(bb))
}

func copyFile(src, dst string) error {
	in, err := os.Open(src)
	if err != nil {
		return err
	}
	defer in.Close()
	os.MkdirAll(filepath.Dir(dst), 0o755)
	tmp := dst + ".tmp"
	out, err := os.Create(tmp)
	if err != nil {
		return err
	}
	if _, err = io.Copy(out, in); err != nil {
		out.Close()
		os.Remove(tmp)
		return err
	}
	out.Close()
	os.Remove(dst)
	return os.Rename(tmp, dst)
}

func copyTree(src, dst string) {
	filepath.Walk(src, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil
		}
		rel, _ := filepath.Rel(src, path)
		if info.IsDir() {
			return os.MkdirAll(filepath.Join(dst, rel), 0o755)
		}
		copyFile(path, filepath.Join(dst, rel))
		return nil
	})
}

// ---------------------------------------------------------------- istemci yamasi

const (
	origSHA    = "deee000a11e534acbc8d768896b3dbb8df14041759568c51b14f8317748bfeda"
	patchedSHA = "07e36cd183acb39fb375c010d45c9d20fb3b411f678732afe83ec9eb4bf185d4"
	clientExe  = "mb_warband_wse2_x64_coop5.exe"
	origExe    = "mb_warband_wse2_x64.exe"
	serverExe  = "mb_warband_wse2_dedicated_campaign_x64.exe"
	battleExe  = "mb_warband_wse2_dedicated_x64.exe"

	patchedServerExe = "mb_warband_wse2_dedicated_campaign_x64_coop.exe"
	serverOrigSHA    = "fb06a2a39de838f699f30236194d62d313f3803dfc23439b319d470cec505000"
	serverPatchedSHA = "c190501a4ec8e35770902b500dddea9f5e321ddd3e1835c6b1e091c2ea8551a6"
	serverSaveSHA    = "dc8fc99b3e229ed277f8b4c1d1eef828c521eaf9d238cfe823a23f84a3f14628" // serverSavePatches, v31
	serverPaceSHA    = "64b766bd0b7ada7789384c7a8b24190f7cdd515bd20b62ccb858ac9c4a22504f" // serverPacePatches, v31
	patchedBattleExe = "mb_warband_wse2_dedicated_x64_coop.exe"
	battleOrigSHA    = "ae9bcf66b39e1f22c322f16ab365608da0def5fb1bca29cb8fc0ba116fb2faa3"
	battlePatchedSHA = "7b12ff2519bdca06da5b71235dec4b84d690f3312cae9aa027ad1bad77027fbc"
	serverCrashSHA   = "57bf6c11305444fe0c2fa688fbd41ee844b4c360e08925ec770523be12b57b20" // serverCrashPatches alone
)

type patch struct {
	off      int
	old, new string
}

var serverCrashPatches = []patch{
	{0x220, "29a32c00", "00a42c00"},       // .text now covers the added code
	{0x85a55, "e8c6f4ffff", "e8d64c2400"}, // relation check of a party joining a battle
	// If the other side is gone, answer -1 (hostile: do not join). Otherwise the original check.
	{0x2ca730, "00000000000000000000000000000000000000000000000000000000000000000000000000000000000000", "515241504883ec20e83371dbff4883c42041585a5984c07405e9d2a7dbfff30f100501000000c3000080bf"},
}

// When reliable data piled up, the server sent one packet every 0.1 s whatever the ping was: it divided
// where it had to multiply. Skipping that branch keeps the normal pace.
var serverPacePatches = append(append([]patch{}, serverCrashPatches...), patch{0xC599C, "74", "eb"})

// The scene servers have the same mistake. In a battle the list of men, blows and arrows piles up for whoever plays
// over the internet, and everything, the movements as well, reached him ten times a second instead of thirty.
var battlePatches = []patch{{0xF87EC, "74", "eb"}}

// battleServerExe returns the scene server to start. The original file is never changed.
func battleServerExe(root string) (name, problem string) {
	if problem = buildPatched(filepath.Join(root, battleExe), filepath.Join(root, patchedBattleExe), battleOrigSHA, battlePatchedSHA, battlePatches); problem != "" {
		return battleExe, problem
	}
	return patchedBattleExe, ""
}

// The server never removes the footprints parties leave on the map: about 1000 per campaign hour, all
// of them in every save. It adds none any more and writes an empty list. Old saves shrink with the next save.
var serverSavePatches = append(append([]patch{}, serverPacePatches...),
	patch{0x80D70, "4c", "c3"}, // add a footprint
	patch{0x80ED0, "40", "c3"}, // the same, second place
	patch{0x7BAE0, "88", "80"}, // save: number of footprints = 0
	patch{0x7BB27, "88", "80"}, // save: skip the footprints
)

// A party can keep the number of a map battle that is over: the end of a battle skips parties that are switched
// off at that moment (22.12.2026: two players after a duel). The number is soon given to a battle of others. Then
// the party stands still for good, and party_leave_cur_battle ended the battle of the others instead of freeing it.
// Now mbParty::leaveBattle ends a battle only for one of its two sides. Everybody else just leaves.
var serverPatches = append(append([]patch{}, serverSavePatches...),
	patch{0xDD543, "e8284ff9ff", "e818d21e00"},
	patch{0x2CA760, "0000000000000000000000000000000000000000000000000000000000000000", "83791001750d8b570c395148740d39514c74088b570ce9558adaffe9f07cdaff"},
	// A packet has room for about 190 positions, and every party on the map waited for its turn, the player's own as well.
	// Now the party of the player who gets the packet goes first. These two lines are printed by tools/map_smoothing.py.
	patch{0xd4f05, "f30f100563602200488b742430c783ec0300000000803f", "e976581f00909090909090909090909090909090909090"},
	patch{0x2ca780, "0000000000000000000000000000000000000000000000000000000000000000000000000000", "b80000803f3bbb040400007505b8286b6e4e660f6ec08983ec030000488b742430e976a7e0ff"},
	// Packets were at least 1/30 s apart: exactly two turns of the server, so chance made it two or three. With 0.025 s
	// it is always two. The limits for the size of a packet and for the connection stay.
	patch{0xD484F, "dd652200", "d5652200"},
	// A player and another party met when 0.30 units were between them, which looks far on the screen. Now it is 0.22.
	// Towns, castles, villages and two AI parties keep 0.30. These two lines are printed by tools/contact_distance.py.
	patch{0xd807a, "f30f108610010000f30f588710010000", "e929271f009090909090909090909090"},
	patch{0x2ca7a8, "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000", "f30f108610010000f30f588710010000f7865801000000040000751a83bfe857000001750983bee8570000017408f30f590505000000e9a7d8e0ffbcbb3b3f"},
	// stop_time ended the turn before the triggers, so nobody could ask the server to go on. Now the turn has a length of 0:
	// the clock and the parties stand, the server still hears everybody. These lines are printed by tools/world_pause.py.
	patch{0x7f717, "833daa042f0004740f33db899f8c5e01004883c4385f5bc3", "0fb6870c040000ffc8f30f2ac0f30f59c890909090909090"},
	// Ctrl+Space: the same number makes the world faster, so stop_time must not make 1 of it.
	patch{0xfe60e, "4539390f95c1", "418b09909090"},
)

var patches = []patch{
	{0x250, "0549", "004a"},
	{0x106e3b, "44883db5925700", "90909090909090"},
	{0x106e8d, "04", "06"},
	{0x18a0c2, "0f86c9030000", "909090909090"},
	{0x18a0cf, "0f84bc030000", "909090909090"},
	{0x18a0dc, "74", "eb"},
	{0x18a150, "833d", "eb18"},
	{0x18a26e, "0f8553010000", "909090909090"},
	{0x18b304, "8bc8c1f904", "e9079a3800"},
	{0x514d10, "000000000000000000000000000000000000", "85c00f882067c7ff8bc8c1f904e9e765c7ff"},
	// An arrow in the shield of a man who has just been taken off the field: his model is gone and the game
	// crashed (22.12.2026, mbAgent::attachMissileToShield). The engine checks this for arrows in the body only.
	{0x62ef6, "83b97c0a0000000f8c86010000", "e9271e4b009090909090909090"},
	{0x514d22, "0000000000000000000000000000000000000000000000000000000000000000", "4883b9b00a0000000f8459e3b4ff83b97c0a0000000f8c4ce3b4ffe9c1e1b4ff"},
	// A client introduces itself to a server with a "random" number, but every game starts the same row of numbers.
	// The server tells new clients apart by number and IP alone, and in the tunnel everybody is 127.0.0.1. Two players
	// with the same count of connections who went into a scene together were one client to it: nobody got in
	// (22.12.2026, three times). The row now starts from the clock of the processor.
	{0x180d78, "ba71150000", "0f31929090"},
	// The party icons on the campaign map jumped: positions come at most 30 times a second and were drawn raw. The drawn
	// icon now follows the received position in 0.1 s (0.06 s for the player's own party); a jump over 6 units is drawn
	// at once. The position itself is not changed. These four lines are printed by tools/map_smoothing.py.
	{0x1c30cf, "0f1097a8000000", "e96e1c35009090"},
	{0x514d42, "000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000", "0f1097a8000000833db8b21600040f85850000000f1098900000000f28e20f5ce30f28c40f59c00f12c80f28e80fc6ed55f30f58c5f30f58c1f30f100d5d0000000f2fc8765350488b05102812008b80180400003b470cb8cdcccc3d7505b88fc2753d660f6ec058f30f59056eaf1100410f28cdf30f5ec8f30f1005a27707000f2fc176140f57c0f30f5fc80fc6c9000f59e10f58dc0f28d3e9f6e2caff00001042"},
	// An order on the map waited up to 1/30 s for the next packet of the client. Now it leaves in the same frame.
	{0x1995a0, "488bc45557", "e93fb83700"},
	{0x514de4, "000000000000000000000000000000000000000000000000", "4889e05557488b2d8819160083a5c403000000e9a947c8ff"},
	// Space, Ctrl and a click in the pause are messages of the module: they waited the same way. The call that sends one to
	// the server now sets the time first, from the padding after mbnetPlayer::fillPacket. Printed by tools/map_smoothing.py.
	{0x1ef917, "e8e4e0fcff", "e8b7e5fcff"},
	{0x1bded3, "cccccccccccccccccccccccc", "83a1c403000000e921fbffff"},
	// The trip from the map to a battle and back showed the empty server list and a loading screen without a bar. The list
	// is now covered by the loading picture while it connects by itself (it comes back when that fails), and the bar goes on
	// from one screen to the next. A window that closes with a
	// connection asked for goes straight to the connecting (0xf44a0). The code lies over the random hints of the loading screen. Printed by tools/one_screen.py.
	{0x11534a, "e8c1fd2200", "e82e030000"},
	{0x115580, "4c8d5424584c89542448c74424503000000044896c2440c644245800488b05656945004889442458488b056169450048894424600fb7055d69450066894424680fb605536945008844246ac7442454120000004c8d5da84c895d98c745a03000000044896d90c645a800488b052f694500488945a8488b052c694500488945b00fb70529694500668945b80fb605206945008845bac745a412000000488d4508488945f848c745003000000044896df0c6450800488b3d15bc59004c8b4708488bdf418078190075410f1f8000000000498b40284d8bca4c2bc8660f1f4400000fb610420fb60c082bd1750748ffc085c975ed85d279064d8b4010eb06498bd84d8b00418078190074c6483bdf7430488b5328492bd266660f1f840000000000410fb60a410fb604122bc8750749ffc285c075ec85c948899df000000079074889bdf0000000488d85f000000048393875050f28f7eb2e488d542440488d0d6dbb5900e8a83df9ff33d2488b4808e8299339000f57f6f20f5af04c8b5d98488b3d4bbb59004c8b47084c8bd741807819007537498b40284d8bcb4c2bc80f1f000fb610420fb60c082bd1750748ffc085c975ed85d279064d8b4010eb064d8bd04d8b00418078190074c94c3bd77430498b5228492bd366660f1f840000000000410fb60b410fb604132bc8750749ffc385c075ec85c94c8995f000000079074889bdf0000000488d85f00000004839387422488d5590488d0db3ba5900e8ee3cf9ff33d2488b4808e86f9239000f57fff20f5af8f30f58355c6c4700f30f583d946c4700f30f1005e4694700f30f11442428f30f10058e6b4700f30f114424200f28de0f28d7488d55f0498b4f68e88d4d220049894778488d4508488b4df8483bc87406e8bb3e390090488d45a8488b4d98483bc87406e8a83e390090488d442458488b4c2448483bc87405e8933e3900498b4f78488b01ba00010000ff90100100004c8d25f6904600f30f1035e2684700833dcb1b5200000f8e7b050000ff15b3054000890519a951008b0db31b520083f9017e2169c0fd43030005c39e26008905fda85100c1e81025ff7f000099f7f9448bf2eb03458bf5488d4424584889442448c74424503000000044896c2440c644245800488b057b6645004889442458c744245407000000488d542440e81cd11800488bd8488d4da848894d9848c745a03000000044896d90c645a8008b401485c0746383f8307c47ffc0b9600000003bc10f4ec183c0079983e2078d3c0283e7f88bcfe8f9543000488bf0488d45a8488b4d98483bc87405e8943d3900897da04889759844", "498b8f80000000488b01ff90b8010000488d542440832200488d05b16945004889420848b8300000000b00000048894210488d0d186a5200e843781f004885c0750a488b053f6a5200488b004989c64c8d2526030000bb010000004c89f1e8dda61b004889c74889c1e8d2a21b00498b4f68488b014989f889daff90300100004889f94c89e24d8d442408e850001c004889f9418b542410e8e31a1c004983c414ffc383fb0475b349897f78498b4f70488b01ba10000100ff9010010000498b4f70488b01488d159c020000ff9000010000498b4f70488b01488d1590020000ff90f0010000498b4f70488b01ba6ab5d4ffff9080010000e9e9080000833dfcaa6300007505e985fa2200c353574883ec284889cfe8860d00000fb6d86b97880000002381c2a80200004889f9e80900000089d84883c4285f5bc34883ec38488b4978f30f2ac2f30f590529020000488d154e020000f30f5802f30f114424208b420c894424244c8d442420e86fff1b004883c438c348894c2408f30f114c24104883ec28e82d0000004883c428f30f104c2410488b4c2408e9d766040083255faa630000e80d0000004c8d9c2458010000e99a66040053564883ec68ff15d506400089c6488b1d24d55900803da2a956000075278b05d9515f0085c0740883e80383f8027715833d16aa630002757a83250daa630000e9cb00000089350aaa6300833dfba9630000755f8935f7a96300ff05eda96300ff05e3a963004889d9e86bfbffff8325d4a9630000488d4c2440832100488d05857f45004889410848b83000000017000000488941104889cae81bd218004989c0488d542430488b4b70488b01ff9098010000833d93a9630001755489f02b0591a963003dbc020000772f89f12b0d7ea9630081f9983a0000771f69c19600000081c1e803000099f7f98d90fe0100004889d9e88cfeffffeb16ff054da96300488b5368488d0deeb15400e8492523004883c4685e5bc3833db3a75600040f8582000000803d95a85600007479b8401044000fa3d0736f4883ec38c60584505f0000488b0dc0505f004885c97426488d542420ff155800400085c07417817c242003010000750db901000000ff1537ff3f00ebcec60545a8560000488b059fd3590031c9898888010000380d2fa856000f95c18d0c4d040000008948084883c438ba0300000048895c2408e9beebfdff903108ac3c3108ac3c00000000e3a51b3df6cf533aec51b83d77be9f3dc3f5683f8716d93d10151af0a69bc43d9eefa73d8b6c673f60e5d03d06080bffa69bc43d9eefa73d4260e53d60e5d03d121a92ff"},
	{0x11621d, "e8fe010000", "e86af4ffff"},
	{0x15bdc9, "4c8d9c2458010000", "e95099fbff909090"},
	{0x15bdf0, "48894c2408", "e90199fbff"},
	{0xf44a0, "48895c2408", "e9a9130200"},
	// The button of the time on the map: a presentation of the module closed the map, so the map window now has one of its own,
	// the last one of the module (prsnt_coop_time). Printed by tools/map_button.py.
	{0x11bb76, "e805330000", "e8859effff"},
	{0x11d45a, "e8a1100000", "e8ed85ffff"},
	{0x115a00, "8b55f84885d20f84840000008b45048d3c0385ff7e618b4da03bcf7f5a8d470103c93bc80f4dc183c0079983e2078d1c0283e3f88bcbe8d9533000488bf08b4da4ffc14c63c1488b5598488bc8e8ae243900488d45a8488b4d98483bc87405e8603c3900895da0488975988b5da48b4504488b55f8eb04488b7598ffc04c63c04863cb4803cee875", "534883ec204889cbe873940000488d0daca7630048c7413800000000833de5a55600047521448b0584755b0041ffc8488b53684531c9e8c59a0f0048c705721b5200000000004883c4205bc34883ec28e8ab8a0000833daca55600047525488d0d5ba763004883793800741748890d451b5200e898910f0048c705351b5200000000004883c428c3"},
	// Space gave the own party the order to stay, and the click was gone. The server stops the world now. Printed by tools/world_pause.py.
	{0x11d5f2, "0f85fa000000", "e9fb00000090"},
	// While the world stood, the client counted on and the module put its clock back: the triggers that read the keys no longer ran.
	{0xdbd37, "389f340400007414833dc2425a00047414899fbc5e0100e9b9060000833dae425a00047519f30f1005bc3f5500f30f59c6f30f1187bc5e0100e944020000", "8a8f34040000899fbc5e0100833dbe425a0004751d84c97514f30f1005c83f5500f30f59c6f30f1187bc5e0100e95002000084c90f859b06000090909090"},
	// "Quit without saving" on the map opened the empty list of servers. Now it closes the game the way the engine does.
	{0xbe050, "c605a6c8640000660f1f8400000000", "488b0539935700c60001e937020000"},
}

func sha(b []byte) string { h := sha256.Sum256(b); return hex.EncodeToString(h[:]) }

// ensurePatchedClient: oyuncunun kendi WSE2 1.1.5.8 exe'sinden yamali istemciyi uretir.
// Donus: "" basari, aksi halde hata anahtari (err_wse2_missing / err_wse2_version / err_patch)
func ensurePatchedClient(root string) string {
	return buildPatched(filepath.Join(root, origExe), filepath.Join(root, clientExe), origSHA, patchedSHA, patches)
}

// campaignServerExe returns the campaign server to start. Every crash seen so far was an AI party
// joining a battle whose other side had just left the map: the engine then reads party -1. The
// patched copy makes the party skip that battle. The original file is never changed, and another
// WSE2 build keeps using it.
func campaignServerExe(root string) (name, problem string) {
	for _, set := range []struct {
		sum  string
		list []patch
	}{{serverPatchedSHA, serverPatches}, {serverSaveSHA, serverSavePatches}, {serverPaceSHA, serverPacePatches}, {serverCrashSHA, serverCrashPatches}} {
		problem = buildPatched(filepath.Join(root, serverExe), filepath.Join(root, patchedServerExe), serverOrigSHA, set.sum, set.list)
		if problem != "err_patch" { // the crash must stay away even if a later change does not fit
			break
		}
	}
	if problem != "" {
		return serverExe, problem
	}
	return patchedServerExe, ""
}

func campaignRunning() bool { return processRunning(serverExe) || processRunning(patchedServerExe) }

func buildPatched(src, dst, wantSrc, wantDst string, list []patch) string {
	if b, err := os.ReadFile(dst); err == nil && sha(b) == wantDst {
		return ""
	}
	data, err := os.ReadFile(src)
	if err != nil {
		return "err_wse2_missing"
	}
	if sha(data) != wantSrc {
		return "err_wse2_version"
	}
	for _, p := range list {
		o, _ := hex.DecodeString(p.old)
		n, _ := hex.DecodeString(p.new)
		if p.off+len(o) > len(data) || !bytes.Equal(data[p.off:p.off+len(o)], o) {
			return "err_patch"
		}
		copy(data[p.off:], n)
	}
	if sha(data) != wantDst {
		return "err_patch"
	}
	if os.WriteFile(dst, data, 0o755) != nil {
		return "err_patch"
	}
	return ""
}

// ---------------------------------------------------------------- ayarlar ve dunyalar

type World struct {
	TestMode bool   `json:"test_mode,omitempty"`
	Name     string `json:"name"`
	Slot     int    `json:"slot"`
	Last     int64  `json:"last"`
	Rules    *Rules `json:"rules,omitempty"` // nil = a world from before v38, server_config.ini decides
}

// Rules are what the host chooses for a world. They are read when the world opens, so a change
// counts from the next opening on.
type Rules struct {
	BattleSize   int `json:"battle_size"`   // men on the field at the same time, both sides together
	CombatSpeed  int `json:"combat_speed"`  // engine value, 0 slowest ... 4 fastest
	PlayerDamage int `json:"player_damage"` // percent of the damage players take: 25, 50, 100
	FriendlyFire int `json:"friendly_fire"` // percent of the damage between friends: 0, 50, 100
	LordHelp     int `json:"lord_help"`     // who joins a running battle: 0 nobody, 1 friends, 2 everybody, 3 who follows the player
	Loot         int `json:"loot"`          // percent of the Native spoils after a battle: 100, 200, 300
	Soldier      int `json:"soldier"`       // who falls goes on as one of his own soldiers: 1 any, 2 not at all, 3 a weak one, 4 a middling one, 5 the best
}

const (
	battleSizeMin = 100
	battleSizeMax = 500
)

func defaultRules() Rules {
	return Rules{BattleSize: 200, CombatSpeed: 2, PlayerDamage: 100, FriendlyFire: 0, LordHelp: 3, Loot: 100, Soldier: 1}
}

// clean replaces whatever the interface cannot have sent with the default.
func (r Rules) clean() Rules {
	d := defaultRules()
	if r.BattleSize < battleSizeMin || r.BattleSize > battleSizeMax {
		r.BattleSize = d.BattleSize
	}
	if r.CombatSpeed < 0 || r.CombatSpeed > 4 {
		r.CombatSpeed = d.CombatSpeed
	}
	if r.PlayerDamage != 25 && r.PlayerDamage != 50 && r.PlayerDamage != 100 {
		r.PlayerDamage = d.PlayerDamage
	}
	if r.FriendlyFire != 0 && r.FriendlyFire != 50 && r.FriendlyFire != 100 {
		r.FriendlyFire = d.FriendlyFire
	}
	if r.LordHelp < 0 || r.LordHelp > 3 {
		r.LordHelp = d.LordHelp
	}
	if r.Loot != 100 && r.Loot != 200 && r.Loot != 300 { // a world from before v43 has none
		r.Loot = d.Loot
	}
	if r.Soldier < 1 || r.Soldier > 5 { // a world from before v49 has none
		r.Soldier = d.Soldier
	}
	return r
}

// rulesConfig writes the rules of a world into the [Coop] section of a server INI.
func rulesConfig(data []byte, rules *Rules) ([]byte, error) {
	if rules == nil {
		return data, nil
	}
	r := rules.clean()
	text := regexp.MustCompile(`(?mi)^[ \t]*(battle_size|player_damage|friendly_fire|lord_help|loot|soldier)[ \t]*=.*\r?\n?`).ReplaceAllString(string(data), "")
	at := regexp.MustCompile(`(?mi)^\[Coop\][ \t]*\r?$`).FindStringIndex(text)
	if at == nil {
		return nil, fmt.Errorf("missing Coop section")
	}
	lines := fmt.Sprintf("\nbattle_size=%d\nplayer_damage=%d\nfriendly_fire=%d\nlord_help=%d\nloot=%d\nsoldier=%d", r.BattleSize, r.PlayerDamage, r.FriendlyFire, r.LordHelp, r.Loot, r.Soldier)
	return []byte(text[:at[1]] + lines + text[at[1]:]), nil
}

// battleRules sets the console commands of a scene server. How much a friend is hurt is decided by the
// module (friendly_fire in [Coop]), the engine only has to let the blow through.
func battleRules(text string, rules *Rules) string {
	r := defaultRules()
	if rules != nil {
		r = rules.clean()
	}
	hit := 0
	if r.FriendlyFire > 0 {
		hit = 1
	}
	for _, kv := range []struct {
		key   string
		value int
	}{{"set_combat_speed", r.CombatSpeed}, {"set_friendly_fire", hit}, {"set_melee_friendly_fire", hit},
		{"set_friendly_fire_damage_friend_ratio", hit * 100}, {"set_friendly_fire_damage_self_ratio", 0}} {
		line := fmt.Sprintf("%s %d", kv.key, kv.value)
		re := regexp.MustCompile(`(?m)^` + kv.key + `[ \t]+\d+`)
		if re.MatchString(text) {
			text = re.ReplaceAllString(text, line)
		} else {
			text = regexp.MustCompile(`(?m)^start\b`).ReplaceAllString(text, line+"\r\nstart")
		}
	}
	return text
}

func applyBattleRules(path string, rules *Rules) {
	b, err := os.ReadFile(path)
	if err != nil {
		return
	}
	if t := battleRules(string(b), rules); t != string(b) {
		_ = os.WriteFile(path, []byte(t), 0o644)
	}
}

type Settings struct {
	Lang        string  `json:"lang"`
	Worlds      []World `json:"worlds"`
	WarbandRoot string  `json:"warband_root,omitempty"`
	Direct      bool    `json:"direct,omitempty"` // allow Steam to connect players without a relay
	LAN         bool    `json:"lan,omitempty"`    // show the own world to players of the same network
}

const maxWorlds = 10

func settingsDir() string {
	d := os.Getenv("APPDATA")
	if d == "" {
		d, _ = os.UserConfigDir()
	}
	return filepath.Join(d, "WarbandCoopCampaign")
}

// launcherLanguage: the language of Windows for somebody who has not picked one yet.
func launcherLanguage(id uint16) string {
	languages := map[uint16]string{0x1f: "tr", 0x04: "cns", 0x15: "pl", 0x07: "de", 0x0c: "fr", 0x0a: "es", 0x19: "ru", 0x16: "pt"}
	if lang := languages[id&0x3ff]; lang != "" {
		return lang
	}
	return "en"
}

// loadSettings: yeni yer %APPDATA%; yoksa eski Python baslaticisinin ayari (dunyalar kaybolmasin)
func loadSettings(root string) Settings {
	s := Settings{Lang: launcherLanguage(systemLanguageID())}
	paths := []string{
		filepath.Join(settingsDir(), "settings.json"),
		filepath.Join(root, "Modules", modName, "launcher", "launcher_settings.json"),
	}
	for _, p := range paths {
		if b, err := os.ReadFile(p); err == nil && json.Unmarshal(b, &s) == nil {
			break
		}
	}
	if s.Lang == "" {
		s.Lang = "tr"
	}
	if s.Worlds == nil {
		s.Worlds = []World{{Name: "CoopCampaign", Slot: 0}}
	}
	if len(s.Worlds) > maxWorlds {
		s.Worlds = s.Worlds[:maxWorlds]
	}
	return s
}

func saveSettings(s Settings) {
	os.MkdirAll(settingsDir(), 0o755)
	b, _ := json.MarshalIndent(s, "", "  ")
	os.WriteFile(filepath.Join(settingsDir(), "settings.json"), b, 0o644)
}

func sortedWorlds(ws []World) []World {
	out := append([]World(nil), ws...)
	sort.SliceStable(out, func(i, j int) bool { return out[i].Last > out[j].Last })
	return out
}

func commonDocumentsDirs() []string {
	home, _ := os.UserHomeDir()
	out := []string{}
	for _, env := range []string{"OneDrive", "OneDriveConsumer", "OneDriveCommercial"} {
		if v := os.Getenv(env); v != "" {
			out = append(out, filepath.Join(v, "Documents"), filepath.Join(v, "Belgeler"))
		}
	}
	return append(out, filepath.Join(home, "Documents"), filepath.Join(home, "Belgeler"),
		filepath.Join(home, "OneDrive", "Documents"), filepath.Join(home, "OneDrive", "Belgeler"))
}

// worldSaveFiles: <Belgeler>\Mount&Blade Warband*\CoopCampaign\Savegames\sgNN.sav
func worldSaveFiles(root string, slot int) ([]string, error) {
	dirs := []string{}
	for _, base := range append(documentsDirs(), root) {
		if base == "" {
			continue
		}
		dirs = append(dirs, filepath.Join(base, "Mount&Blade Warband WSE2", modName, "Savegames"))
		for _, pattern := range []string{"Mount&Blade Warband*", "*Savegames*"} {
			matches, err := filepath.Glob(filepath.Join(base, pattern))
			if err != nil {
				return nil, err
			}
			for _, match := range matches {
				dir := filepath.Join(match, modName)
				if pattern == "Mount&Blade Warband*" {
					dir = filepath.Join(dir, "Savegames")
				}
				dirs = append(dirs, dir)
			}
		}
	}
	return findWorldSaves(dirs, slot)
}

func findWorldSaves(dirs []string, slot int) ([]string, error) {
	if slot < 0 || slot >= maxWorlds {
		return nil, fmt.Errorf("invalid save slot: %d", slot)
	}
	pat := regexp.MustCompile(fmt.Sprintf(`(?i)^sg0*%d\.sav$`, slot))
	seen := map[string]bool{}
	found := []string{}
	for _, dir := range dirs {
		resolved, err := filepath.EvalSymlinks(dir)
		if os.IsNotExist(err) {
			continue
		}
		if err != nil {
			return nil, err
		}
		key := strings.ToLower(filepath.Clean(resolved))
		if seen[key] {
			continue
		}
		seen[key] = true
		entries, err := os.ReadDir(resolved)
		if err != nil {
			return nil, err
		}
		for _, entry := range entries {
			if pat.MatchString(entry.Name()) {
				if !entry.Type().IsRegular() {
					return nil, fmt.Errorf("invalid file type in save slot %d", slot)
				}
				found = append(found, filepath.Join(resolved, entry.Name()))
			}
		}
	}
	return found, nil
}

func campaignStartError(saves []string, isNew bool) string {
	if len(saves) > 1 {
		return "err_save_ambiguous"
	}
	if isNew {
		if len(saves) != 0 {
			return "err_save_exists"
		}
		return ""
	}
	if len(saves) == 0 {
		return "err_save_missing"
	}
	file, err := os.Open(saves[0])
	if err != nil {
		return "err_save_inspect"
	}
	defer file.Close()
	var header [12]byte
	if _, err := io.ReadFull(file, header[:]); err != nil {
		return "err_save_incompatible"
	}
	if string(header[:4]) != "WRDR" || binary.LittleEndian.Uint32(header[4:8]) != 1174 ||
		binary.LittleEndian.Uint32(header[8:12]) != campaignSaveVersion {
		return "err_save_incompatible"
	}
	return ""
}

func campaignModuleVersionMatches(path string) bool {
	data, err := os.ReadFile(path)
	if err != nil {
		return false
	}
	for _, key := range []string{"module_version", "compatible_savegame_module_version"} {
		field := regexp.MustCompile(`(?m)^[ \t]*` + key + `[ \t]*=[ \t]*(\d+)[ \t]*(?:#[^\r\n]*)?\r?$`)
		values := field.FindAllSubmatch(data, -1)
		if len(values) != 1 || string(values[0][1]) != fmt.Sprint(campaignSaveVersion) {
			return false
		}
	}
	return true
}

func campaignCompatibility(dir string) string {
	if !campaignModuleVersionMatches(filepath.Join(dir, "module.ini")) {
		return ""
	}
	data, err := os.ReadFile(filepath.Join(dir, "build-manifest.json"))
	if err != nil {
		return ""
	}
	var manifest struct {
		Protocol      int               `json:"protocol"`
		Files         map[string]string `json:"files"`
		Compatibility string            `json:"compatibility_id"`
	}
	if json.Unmarshal(data, &manifest) != nil || fmt.Sprintf("v%d", manifest.Protocol) != versionTag {
		return ""
	}
	for _, name := range campaignModuleFiles {
		if want := manifest.Files[name]; want == "" || fileSHA256(filepath.Join(dir, filepath.FromSlash(name))) != want {
			return ""
		}
	}
	names := append([]string(nil), campaignModuleFiles...)
	sort.Strings(names)
	var canonical strings.Builder
	for _, name := range names {
		fmt.Fprintf(&canonical, "%s\n%s\n", name, manifest.Files[name])
	}
	identity := sha([]byte(canonical.String()))
	if manifest.Compatibility != "" && manifest.Compatibility != identity {
		return ""
	}
	return identity
}

func verifyCampaignModule(dir string) bool { return campaignCompatibility(dir) != "" }

// Move only an unambiguous save to a new directory on the same volume.
func backupWorldSave(path string) error {
	dir := filepath.Join(filepath.Dir(path), "_silinen")
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return err
	}
	backup, err := os.MkdirTemp(dir, "world-")
	if err != nil {
		return err
	}
	return os.Rename(path, filepath.Join(backup, filepath.Base(path)))
}

// campaignSessionConfig produces a per-process server INI without modifying the source.
func campaignSessionConfig(data []byte, slot int, testMode bool, testers string) ([]byte, error) {
	text := regexp.MustCompile(`(?mi)^[ \t]*(test_world|test_uids|save_slot)[ \t]*=.*\r?\n`).ReplaceAllString(string(data), "")
	section := regexp.MustCompile(`(?mi)^\[Coop\][ \t]*\r?$`)
	at := section.FindStringIndex(text)
	if at == nil {
		return nil, fmt.Errorf("missing Coop section")
	}
	flag := "0"
	allowed := []string{}
	if testMode {
		flag = "1"
		for _, field := range strings.Split(testers, ",") {
			if uid, err := strconv.ParseUint(strings.TrimSpace(field), 10, 31); err == nil && uid > 0 {
				allowed = append(allowed, strconv.FormatUint(uid, 10))
			}
		}
		if len(allowed) == 0 {
			allowed = append(allowed, "all") // the game does not show a player his number
		}
	}
	if slot < 0 || slot >= maxWorlds {
		return nil, fmt.Errorf("invalid save slot")
	}
	return []byte(text[:at[1]] + "\n" + "save_slot=" + strconv.Itoa(slot) + "\n" + "test_world=" + flag + "\n" + "test_uids=" + strings.Join(allowed, ",") + text[at[1]:]), nil
}

// genAdminPassword: her oturum icin kriptografik rastgele 12 karakterli admin sifresi uretir
func genAdminPassword() string {
	const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"
	b := make([]byte, 12)
	if _, err := rand.Read(b); err != nil {
		return fmt.Sprintf("Cp%010d", time.Now().UnixNano()%10000000000)
	}
	for i := range b {
		b[i] = chars[int(b[i])%len(chars)]
	}
	return string(b)
}

// applyAdminPass: campaign.txt veya battle_N.txt icindeki set_pass_admin satirini gunceller
func applyAdminPass(path, pass string) {
	if pass == "" {
		return
	}
	b, err := os.ReadFile(path)
	if err != nil {
		return
	}
	re := regexp.MustCompile(`(?m)^set_pass_admin\s+\S+`)
	t := string(b)
	if re.MatchString(t) {
		t = re.ReplaceAllString(t, "set_pass_admin "+pass)
	} else {
		startRe := regexp.MustCompile(`(?m)^start\b`)
		if startRe.MatchString(t) {
			t = startRe.ReplaceAllString(t, "set_pass_admin "+pass+"\r\nstart")
		} else {
			t = strings.TrimRight(t, "\r\n") + "\r\nset_pass_admin " + pass + "\r\n"
		}
	}
	_ = os.WriteFile(path, []byte(t), 0o644)
}

// ensureBattleFiles: battle_N.txt / battle_config_N.ini yoksa slot 0'inkilerden uretir; varsa iMaxFrameRate=60 uygular
func ensureBattleFiles(root string, slot int, log func(string)) {
	sdir := filepath.Join(root, "Modules", modName, "server")
	port := 7241 + 2*slot
	fpsRe := regexp.MustCompile(`(?m)^iMaxFrameRate=\d+`)
	for _, pr := range [][2]string{{fmt.Sprintf("battle_%d.txt", slot), "battle_0.txt"},
		{fmt.Sprintf("battle_config_%d.ini", slot), "battle_config_0.ini"}} {
		dst := filepath.Join(sdir, pr[0])
		if _, e := os.Stat(dst); e == nil {
			if strings.HasSuffix(pr[0], ".ini") {
				if eb, rerr := os.ReadFile(dst); rerr == nil {
					et := string(eb)
					if nt := fpsRe.ReplaceAllString(et, "iMaxFrameRate=60"); nt != et {
						_ = os.WriteFile(dst, []byte(nt), 0o644)
					}
				}
			} else if strings.HasSuffix(pr[0], ".txt") {
				if eb, rerr := os.ReadFile(dst); rerr == nil {
					et := string(eb)
					if !strings.Contains(et, "set_melee_friendly_fire") {
						nt := regexp.MustCompile(`(?m)^start\b`).ReplaceAllString(et, "set_melee_friendly_fire 0\r\nset_friendly_fire_damage_friend_ratio 0\r\nset_friendly_fire_damage_self_ratio 0\r\nstart")
						if nt != et {
							_ = os.WriteFile(dst, []byte(nt), 0o644)
						}
					}
				}
			}
			continue
		}
		b, err := os.ReadFile(filepath.Join(sdir, pr[1]))
		if err != nil {
			continue
		}
		t := string(b)
		t = regexp.MustCompile(`(?m)^set_port\s+\d+`).ReplaceAllString(t, fmt.Sprintf("set_port %d", port))
		t = regexp.MustCompile(`(?m)^set_server_name\s+\S+`).ReplaceAllString(t, fmt.Sprintf("set_server_name CoopBattle%d", slot))
		t = regexp.MustCompile(`(?m)^iServerPort=\d+`).ReplaceAllString(t, fmt.Sprintf("iServerPort=%d", port))
		t = fpsRe.ReplaceAllString(t, "iMaxFrameRate=60")
		t = regexp.MustCompile(`(?m)^sLogPath=.*$`).ReplaceAllString(t, fmt.Sprintf("sLogPath=Logs/coop_battle_%d.log", slot))
		if os.WriteFile(dst, []byte(t), 0o644) == nil {
			log(fmt.Sprintf("[SAVAS] %s olusturuldu (port %d).", pr[0], port))
		}
	}
}

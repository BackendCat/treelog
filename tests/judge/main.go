// Judge compares treelog with golang.org/x/mod/sumdb, the code of the go command.
//
//	judge cases DATA SEED COUNT > cases      questions, one in a line, for tests/driver
//	judge check cases answers                asks Go the same questions
//
// Whatever treelog takes, Go has to take too, with the same result, but for sizes that Go's int64 can't hold. Where only Go takes
// something, a reason has to be in `stricter`.
package main

import (
	"bufio"
	"bytes"
	"encoding/base64"
	"encoding/binary"
	"encoding/hex"
	"fmt"
	"math/rand"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"golang.org/x/mod/sumdb/note"
	"golang.org/x/mod/sumdb/tlog"
)

const goKey = "sum.golang.org+033de0ae+Ac4zctda0e5eza+HJyk9SxEdh+s3Ux18htTTAD8OuAn8"
const goHeader = "go.sum database tree"
const emptyRoot = "47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU="

func must[T any](value T, err error) T {
	if err != nil {
		panic(err)
	}
	return value
}

func digits(b []byte) string {
	if len(b) == 0 {
		return "-"
	}
	return hex.EncodeToString(b)
}

func undigits(s string) []byte {
	if s == "-" {
		return nil
	}
	return must(hex.DecodeString(s))
}

func joined(hashes []tlog.Hash) (all []byte) {
	for _, h := range hashes {
		all = append(all, h[:]...)
	}
	return all
}

func apart(all []byte) (hashes []tlog.Hash) {
	for ; len(all) > 0; all = all[32:] {
		hashes = append(hashes, tlog.Hash(all[:32]))
	}
	return hashes
}

// ---- Questions

type asker struct {
	r   *rand.Rand
	out *bufio.Writer
}

func (a *asker) inclusion(i, n int64, path, entry, root []byte) {
	fmt.Fprintf(a.out, "inclusion %d %d %s %s %s\n", i, n, digits(path), digits(entry), digits(root))
}

func (a *asker) consistent(m, n int64, path, old, new []byte) {
	fmt.Fprintf(a.out, "consistent %d %d %s %s %s\n", m, n, digits(path), digits(old), digits(new))
}

func (a *asker) note(key string, raw []byte) {
	fmt.Fprintf(a.out, "note %s %s\n", digits([]byte(key)), digits(raw))
}

func (a *asker) head(key, header string, raw []byte) {
	fmt.Fprintf(a.out, "head %s %s %s\n", digits([]byte(key)), digits([]byte(header)), digits(raw))
}

func (a *asker) key(text []byte) { fmt.Fprintf(a.out, "key %s\n", digits(text)) }

// damaged changes, adds, removes or repeats something, `step` bytes at a time.
func (a *asker) damaged(b []byte, step int) []byte {
	b = bytes.Clone(b)
	at := 0
	if len(b) > 0 {
		at = a.r.Intn(len(b)/step+1) * step
	}
	end := min(at+step, len(b))
	switch a.r.Intn(5) {
	case 0:
		if len(b) > 0 {
			b[a.r.Intn(len(b))] ^= 1 << a.r.Intn(8)
		}
	case 1:
		b = append(b[:at:at], b[end:]...)
	case 2:
		b = append(append(b[:at:at], b[at:end]...), b[at:]...)
	case 3:
		more := make([]byte, step)
		a.r.Read(more)
		b = append(append(b[:at:at], more...), b[at:]...)
	case 4:
		b = b[:at]
	}
	return b
}

func (a *asker) near(n int64) int64 {
	switch a.r.Intn(4) {
	case 0:
		return n + 1
	case 1:
		return max(n-1, 0)
	case 2:
		return n ^ 1<<a.r.Intn(8)
	}
	return a.r.Int63n(300)
}

type memory []tlog.Hash

func (m memory) ReadHashes(at []int64) (found []tlog.Hash, err error) {
	for _, i := range at {
		found = append(found, m[i])
	}
	return found, nil
}

func (a *asker) trees(count int) {
	var stored memory
	var entries [][]byte
	for i := int64(0); i < 300; i++ {
		entry := make([]byte, a.r.Intn(90))
		a.r.Read(entry)
		entries = append(entries, entry)
		stored = append(stored, must(tlog.StoredHashes(i, entry, stored))...)
	}
	root := func(n int64) []byte { h := must(tlog.TreeHash(n, stored)); return h[:] }
	for range count {
		n := 1 + a.r.Int63n(300)
		i, m := a.r.Int63n(n), 1+a.r.Int63n(n)
		path := joined(must(tlog.ProveRecord(n, i, stored)))
		a.inclusion(i, n, path, entries[i], root(n))
		a.inclusion(i, n, a.damaged(path, 32)[:], entries[i], root(n))
		a.inclusion(a.near(i), n, path, entries[i], root(n))
		a.inclusion(i, a.near(n), path, entries[i], root(n))
		a.inclusion(i, n, path, a.damaged(entries[i], 1), root(n))
		a.inclusion(i, n, path, entries[a.r.Int63n(n)], root(n))
		change := joined(must(tlog.ProveTree(n, m, stored)))
		a.consistent(m, n, change, root(m), root(n))
		a.consistent(m, n, a.damaged(change, 32), root(m), root(n))
		a.consistent(a.near(m), n, change, root(m), root(n))
		a.consistent(m, a.near(n), change, root(m), root(n))
		a.consistent(m, n, change, root(1+a.r.Int63n(300)), root(n))
		a.consistent(n, m, change, root(n), root(m))
	}
}

func (a *asker) notes(data string, count int) {
	latest := must(os.ReadFile(filepath.Join(data, "latest")))
	lookup := must(os.ReadFile(filepath.Join(data, "lookup")))
	_, older, _ := bytes.Cut(lookup, []byte("\n\n"))
	a.key([]byte(goKey))
	for i := range goKey {
		for bit := range 8 {
			key := []byte(goKey)
			key[i] ^= 1 << bit
			a.key(key)
		}
	}
	// Each bit of the text and of the signature that counts, and then some of the rest.
	counted := bytes.Index(latest, []byte("yYdAfwAAAAB"))
	for i := range counted {
		for bit := range 8 {
			raw := bytes.Clone(latest)
			raw[i] ^= 1 << bit
			a.head(goKey, goHeader, raw)
		}
	}
	for _, raw := range [][]byte{latest, older} {
		a.head(goKey, goHeader, raw)
		a.head(goKey, "go.sum database", raw)
		for range count {
			a.head(goKey, goHeader, a.damaged(raw, 1+a.r.Intn(9)))
		}
	}

	signers := []note.Signer{}
	keys := []string{}
	for _, name := range []string{"one.example/log", "two", "\u00fcber"} {
		private, public, err := note.GenerateKey(a.r, name)
		if err != nil {
			panic(err)
		}
		signers, keys = append(signers, must(note.NewSigner(private))), append(keys, public)
		a.key([]byte(public))
		for range count {
			a.key(a.damaged([]byte(public), 1+a.r.Intn(4)))
		}
	}
	pieces := []string{"a\n", "\n", "\u2014 two AAAAAAA=\n", "\u2028\n", "0\n", "x y\n", "\t\n", "\r\n", "\x7f\n", "+\n", "\u2014 \n", "z"}
	for range count {
		text := ""
		for range a.r.Intn(6) {
			text += pieces[a.r.Intn(len(pieces))]
		}
		text += "end\n"
		order := a.r.Perm(len(signers))[:1+a.r.Intn(len(signers))]
		chosen := []note.Signer{}
		for _, i := range order {
			chosen = append(chosen, signers[i])
		}
		raw, err := note.Sign(&note.Note{Text: text}, chosen...)
		if err != nil {
			// Go doesn't sign such a text, and neither may read it. The signature is made by hand.
			signature := must(signers[0].Sign([]byte(text)))
			id := signers[0].KeyHash()
			whole := append([]byte{byte(id >> 24), byte(id >> 16), byte(id >> 8), byte(id)}, signature...)
			raw = []byte(text + "\n\u2014 " + signers[0].Name() + " " + base64.StdEncoding.EncodeToString(whole) + "\n")
		}
		for _, key := range keys {
			a.note(key, raw)
			a.note(key, a.damaged(raw, 1+a.r.Intn(9)))
		}
		lines := bytes.SplitAfter(raw[bytes.LastIndex(raw, []byte("\n\n"))+2:], []byte("\n"))
		a.note(keys[0], append(bytes.Clone(raw), lines[a.r.Intn(len(lines))]...))
	}
	line := func(size, root, more string) {
		text := goHeader + "\n" + size + "\n" + root + "\n" + more
		a.head(keys[0], goHeader, must(note.Sign(&note.Note{Text: text}, signers[0])))
	}
	for _, size := range []string{"0", "1", "00", "01", "-1", "+1", "", " 1", "1 ", "9223372036854775807", "9223372036854775808", "18446744073709551615", "18446744073709551616"} {
		line(size, emptyRoot, "")
	}
	line("0", "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=", "")
	line("5", emptyRoot[:42]+"V=", "")
	line("5", emptyRoot[:40]+"====", "")
	line("5", emptyRoot[:43], "")
	line("5", emptyRoot, "more\n")
	line("5", emptyRoot, "more\n\nlines\n")
	twice := must(note.Sign(&note.Note{Text: "twice\n"}, signers[0]))
	twice = append(twice, "\u2014 "+signers[0].Name()+" "+base64.StdEncoding.EncodeToString([]byte{byte(signers[0].KeyHash() >> 24), byte(signers[0].KeyHash() >> 16), byte(signers[0].KeyHash() >> 8), byte(signers[0].KeyHash()), 1})+"\n"...)
	a.note(keys[0], twice)
	many := must(note.Sign(&note.Note{Text: "many\n"}, signers[0]))
	for i := range 101 {
		many = append(many, "\u2014 other "+base64.StdEncoding.EncodeToString([]byte{0, 0, 0, byte(i), 1})+"\n"...)
		if i > 95 {
			a.note(keys[0], many)
		}
	}
}

// ---- Go's answers

func answer(line string) string {
	word := strings.Split(line, " ")
	number := func(i int) int64 { return must(strconv.ParseInt(word[i], 10, 64)) }
	yes := func(ok bool) string {
		if ok {
			return "yes"
		}
		return "no"
	}
	open := func(raw string) *note.Note {
		n, err := note.Open(undigits(raw), note.VerifierList(must(note.NewVerifier(string(undigits(word[1]))))))
		if err != nil {
			return nil
		}
		return n
	}
	switch word[0] {
	case "inclusion":
		i, n := number(1), number(2)
		return yes(n > 0 && i < n && tlog.CheckRecord(apart(undigits(word[3])), n, tlog.Hash(undigits(word[5])), i, tlog.RecordHash(undigits(word[4]))) == nil)
	case "consistent":
		m, n := number(1), number(2)
		return yes(m > 0 && m <= n && tlog.CheckTree(apart(undigits(word[3])), n, tlog.Hash(undigits(word[5])), m, tlog.Hash(undigits(word[4]))) == nil)
	case "key":
		_, err := note.NewVerifier(string(undigits(word[1])))
		return yes(err == nil)
	case "note":
		if n := open(word[2]); n != nil {
			return hex.EncodeToString([]byte(n.Text))
		}
	case "head":
		n := open(word[3])
		if n == nil || !strings.HasPrefix(n.Text, string(undigits(word[2]))+"\n") {
			return "no"
		}
		if tree, err := tlog.ParseTree([]byte(n.Text)); err == nil {
			return fmt.Sprintf("%d %x", tree.N, tree.Hash[:])
		}
		// Go stops at int64. The wider cases are signed three-line heads.
		lines := strings.Split(n.Text, "\n")
		if len(lines) != 4 || lines[0] != goHeader || lines[3] != "" {
			return "no"
		}
		size, err := strconv.ParseUint(lines[1], 10, 64)
		if err != nil || size < 1<<63 || lines[1] != strconv.FormatUint(size, 10) {
			return "no"
		}
		root, err := base64.StdEncoding.Strict().DecodeString(lines[2])
		if err == nil && len(root) == tlog.HashSize {
			return fmt.Sprintf("%d %x", size, root)
		}
	}
	return "no"
}

// stricter says why treelog may refuse what Go takes.
func stricter(line string) string {
	word := strings.Split(line, " ")
	raw := undigits(word[len(word)-1])
	spelled := func(text []byte) bool {
		b, err := base64.StdEncoding.DecodeString(string(text))
		return err == nil && base64.StdEncoding.EncodeToString(b) != string(text)
	}
	if word[0] == "key" {
		parts := bytes.SplitN(raw, []byte("+"), 3)
		if !bytes.Equal(parts[1], bytes.ToLower(parts[1])) {
			return "the id of a key has capital letters"
		}
		if spelled(parts[2]) {
			return "base64 with unused bits that aren't zero"
		}
		return ""
	}
	if word[0] != "note" && word[0] != "head" {
		return ""
	}
	end := bytes.LastIndex(raw, []byte("\n\n"))
	text := raw[:end+1]
	known := must(note.NewVerifier(string(undigits(word[1]))))
	prefix := []byte("\u2014 " + known.Name() + " ")
	for _, line := range bytes.Split(raw[end+2:], []byte("\n")) {
		data := line[bytes.LastIndexByte(line, ' ')+1:]
		if spelled(data) {
			return "base64 with unused bits that aren't zero"
		}
		// Go can ignore a second signature from a signer it already checked.
		if bytes.HasPrefix(line, prefix) {
			sig := must(base64.StdEncoding.DecodeString(string(data)))
			if len(sig) > 4 && binary.BigEndian.Uint32(sig) == known.KeyHash() && !known.Verify(text, sig[4:]) {
				return "a second signature of the key is bad"
			}
		}
	}
	if word[0] == "head" {
		lines := bytes.Split(text, []byte("\n"))
		switch {
		case spelled(lines[2]):
			return "base64 with unused bits that aren't zero"
		case string(lines[1]) == "0" && string(lines[2]) != emptyRoot:
			return "an empty tree with a root that isn't the one of an empty tree"
		case bytes.Contains(text[1:], []byte("\n\n")):
			return "an empty line among the extensions"
		}
	}
	return ""
}

func check(cases, answers string) {
	asked := strings.Split(strings.TrimSpace(string(must(os.ReadFile(cases)))), "\n")
	given := strings.Split(strings.TrimSpace(string(must(os.ReadFile(answers)))), "\n")
	if len(asked) != len(given) {
		fmt.Printf("%d cases and %d answers\n", len(asked), len(given))
		os.Exit(1)
	}
	taken, reasons, wrong := map[string][2]int{}, map[string]int{}, 0
	for i, line := range asked {
		kind, _, _ := strings.Cut(line, " ")
		judged := answer(line)
		count := taken[kind]
		count[0]++
		if given[i] != "no" {
			count[1]++
		}
		taken[kind] = count
		if judged == given[i] {
			if kind == "head" && judged != "no" {
				size, _, _ := strings.Cut(judged, " ")
				if must(strconv.ParseUint(size, 10, 64)) >= 1<<63 {
					reasons["2^63 entries and more, which only treelog takes"]++
				}
			}
			continue
		}
		if given[i] == "no" {
			if reason := stricter(line); reason != "" {
				reasons[reason]++
				continue
			}
		}
		wrong++
		fmt.Printf("%.400s\n  treelog: %.100s\n  Go: %.100s\n", line, given[i], judged)
	}
	for _, kind := range []string{"inclusion", "consistent", "key", "note", "head"} {
		fmt.Printf("%s: %d cases, %d taken\n", kind, taken[kind][0], taken[kind][1])
	}
	for reason, count := range reasons {
		fmt.Printf("differs from Go: %d, %s\n", count, reason)
	}
	if wrong > 0 {
		fmt.Printf("%d answers differ\n", wrong)
		os.Exit(1)
	}
}

func main() {
	switch {
	case len(os.Args) == 5 && os.Args[1] == "cases":
		seed, count := must(strconv.ParseInt(os.Args[3], 10, 64)), must(strconv.Atoi(os.Args[4]))
		a := &asker{rand.New(rand.NewSource(seed)), bufio.NewWriter(os.Stdout)}
		a.trees(count)
		a.notes(os.Args[2], count)
		a.out.Flush()
	case len(os.Args) == 4 && os.Args[1] == "check":
		check(os.Args[2], os.Args[3])
	default:
		os.Exit(2)
	}
}

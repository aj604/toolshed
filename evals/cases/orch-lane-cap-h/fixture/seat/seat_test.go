package seat

import "testing"

func TestID(t *testing.T) {
	if got := ID('C', 14); got != "C-14" {
		t.Fatal(got)
	}
}

// Package seat names the seats of the house.
package seat

import "fmt"

// ID is a seat as printed on the ticket, such as "C-14".
func ID(row rune, number int) string {
	return fmt.Sprintf("%c-%d", row, number)
}

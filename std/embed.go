// Package std bundles Enoch source modules into the compiler binary.
package std

import "embed"

//go:embed *.en py platform
var Sources embed.FS

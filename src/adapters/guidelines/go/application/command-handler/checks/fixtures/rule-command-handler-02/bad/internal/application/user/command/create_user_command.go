package command

type CreateUserCommand struct {
	Name string
}

func (command CreateUserCommand) Validate() bool {
	return command.Name != ""
}


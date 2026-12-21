## GUI is currently unfinished and is not supported.

import tkinter as tk
from tkinter import simpledialog
from tkinter import ttk
from tkinter.simpledialog import askstring

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Secret Santa Generator')
        lbl = ttk.Label(self, text='Participants')
        lbl.pack(anchor='w')
        tv = ttk.Treeview(self, columns=('email',))
        tv.pack()
        tv.heading('#0', text='Name', anchor='w')
        tv.heading('email', text='E-mail', anchor='w')
        self._tv = tv
        add = ttk.Button(self, text='Add', command=self.add_person)
        add.pack()
        rem = ttk.Button(self, text='Remove', command=self.remove_person)
        rem.pack()
        
    def add_person(self):
        tv = self._tv
##        name = askstring('Name', "Enter the participant's name")
##        email = askstring('E-mail', "Enter the participant's e-mail address")
        dlg = NewPersonDialog(self, 'New Participant')
        if dlg.result is None:
            return
        (name, email) = dlg.result
        tv.insert('', tk.END, iid=None, text=name, values=(email,))
        return

    def remove_person(self):
        tv = self._tv
        person = tv.selection()
        tv.delete(person)
        return


class NewPersonDialog(simpledialog.Dialog):

    def body(self, master):
        w = ttk.Label(master, text='Name', justify='left')
        w.grid(row=0, column=0, sticky='W')
        w = ttk.Label(master, text='E-mail', justify='left')
        w.grid(row=1, column=0, sticky='W')

        self.name = ttk.Entry(master, width=50)
        self.name.grid(row=0, column=1, sticky='WE')
        self.email = ttk.Entry(master, width=50)
        self.email.grid(row=1, column=1, sticky='WE')

    def validate(self):
        name = self.name.get()
        email = self.email.get()
        if name and email:
            self.result = (name, email)
            return 1
        else:
            self.result = None
            return 0
        
        
      
if __name__ == '__main__':
    app = App()
    app.mainloop()

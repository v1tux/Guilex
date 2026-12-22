-- Exportacao de PDF pelo Microsoft Word (fallback do GuiLex quando o LibreOffice nao esta instalado).
-- Uso:  osascript _nucleo/exportar_pdf_word.applescript /caminho/peca.docx /caminho/peca.pdf
--
-- Historico (31/08/2026): a versao anterior deixava o documento aberto quando o "close" falhava,
-- porque a referencia ao documento fica obsoleta depois do "save as ... format PDF". Com um
-- documento aberto, a conversao seguinte travava indefinidamente no "open". Agora o fechamento
-- e feito por nome, com varias formas de sintaxe, e o script recusa comecar se houver documento
-- preso, em vez de travar.
on fecharTodos()
	tell application "Microsoft Word"
		repeat 8 times
			if (count of documents) = 0 then return true
			try
				-- a forma que funciona quando as demais falham (18/09/2026): fechar pelo NOME
				close document (name of active document) saving no
			on error
				try
					close active document saving no
				on error
					try
						close document 1 saving no
					on error
						return false
					end try
				end try
			end try
		end repeat
		return ((count of documents) = 0)
	end tell
end fecharTodos

on run argv
	set docxPosix to item 1 of argv
	set pdfPosix to item 2 of argv
	set docxHFS to (POSIX file docxPosix) as string
	set pdfHFS to (POSIX file pdfPosix) as string

	-- 1) O Word precisa comecar sem documento aberto, senao o "open" pode travar.
	with timeout of 60 seconds
		tell application "Microsoft Word"
			if (count of documents) > 0 then
				if not (my fecharTodos()) then
					return "ERRO: ha documento aberto no Word que nao pode ser fechado automaticamente. Feche-o e tente de novo."
				end if
			end if
		end tell
	end timeout

	-- 2) Abrir, salvar como PDF e fechar.
	with timeout of 300 seconds
		tell application "Microsoft Word"
			open file name docxHFS
			save as active document file name pdfHFS file format format PDF
		end tell
	end timeout

	-- 3) Fechamento garantido, para nao envenenar a proxima conversao.
	with timeout of 60 seconds
		my fecharTodos()
	end timeout
	return "ok"
end run

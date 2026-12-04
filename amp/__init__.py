# PyMySQL stands in for mysqlclient so no C compiler is needed on Windows.
import pymysql

pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()

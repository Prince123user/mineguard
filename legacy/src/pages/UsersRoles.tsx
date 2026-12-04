import { rolePermissions, users } from '../data/mockData'

export function UsersRoles() {
  return (
    <div className="page">
      <div className="page-title-row">
        <div>
          <h1>Users and Roles</h1>
          <p className="subtitle">Illustrative sample data</p>
        </div>
        <button type="button" className="btn btn-primary">
          Add user
        </button>
      </div>

      <section className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Role</th>
              <th>Assigned sites</th>
              <th>Status</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <tr key={u.id}>
                <td>{u.name}</td>
                <td>{u.role}</td>
                <td>{u.assignedSites}</td>
                <td>
                  <span className={u.status === 'Active' ? 'pill ok' : 'pill muted'}>{u.status}</span>
                </td>
                <td className="cell-action">
                  <button type="button" className="btn btn-ghost">
                    Edit
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="card">
        <h2>Role permissions</h2>
        <table className="data-table permissions-table">
          <thead>
            <tr>
              <th>Function</th>
              <th>Admin</th>
              <th>Officer</th>
              <th>Inspector</th>
              <th>Mgmt</th>
            </tr>
          </thead>
          <tbody>
            {rolePermissions.map((row) => (
              <tr key={row.fn}>
                <td>{row.fn}</td>
                <td>{row.admin ? 'Yes' : 'No'}</td>
                <td>{row.officer ? 'Yes' : 'No'}</td>
                <td>{row.inspector ? 'Yes' : 'No'}</td>
                <td>{row.mgmt ? 'Yes' : 'No'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  )
}

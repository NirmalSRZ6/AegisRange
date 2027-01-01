import {configure} from '@testing-library/react'

// Cold route imports can exceed the one-second DOM polling budget on Windows.
// Keep the assertions and the application's own network deadlines unchanged.
configure({asyncUtilTimeout: 3500})
